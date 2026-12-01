from miniharness.evals.graders import contains, number
from miniharness.schemas import RunResult

def make_result(answer):
    return RunResult(answer=answer,
                     messages=[],
                     steps=1,
                     stop_reason="answered")

def test_contains_passes_when_text_is_found():
    passed, reason = contains(make_result("It was written by Edwin."), 
                              {"expected": "Edwin"})
    assert passed is True

def test_contains_fails_when_text_is_missing():
    passed, reason = contains(make_result("I do not know"), {"expected": "Edwin"})
    assert passed is False
    
def test_contains_fails_on_empty_answer():
    passed, reason = contains(make_result(""), {"expected": "Edwin"})
    assert passed is False
    
def test_number_passes_when_number_is_found():
    passed, reason = number(make_result("The total is 136"), {"expected": 136})
    assert passed is True

def test_number_ignores_commas():
    passed, reason = number(make_result("It is 7,006,553"), {"expected": 7006553})
    assert passed is True

def test_number_fails_on_similar_number():
    passed, reason = number(make_result("The total is 1136"), {"expected": 136})
    assert passed is False
