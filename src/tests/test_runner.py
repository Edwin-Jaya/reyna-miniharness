from fakes import FakeLLM, text_msg, tool_msg

from miniharness.agent.loop import Agent
from miniharness.evals.runner import run_task
from miniharness.tools import build_default_registry

TASK = {"id": "t1", "category": "test", "prompt": "What is 2+2?",
        "grader": "number", "expected": 4}

def test_run_task_records_tool_calls(tmp_path):
    fake = FakeLLM(
        [
            tool_msg("calculator", {"expression": "2+2"}),
            text_msg("4")
        ]
    )
    agent = Agent(chat=fake.chat, registry=build_default_registry(workspace=tmp_path))
    record = run_task(agent, TASK)
    
    assert record["tool_calls"] == [ {'name': 'calculator', 'arguments': {'expression': '2+2'}}]
    assert record["tool_errors"] == 0
    
def test_run_task_counts_tool_errors(tmp_path):
    fake = FakeLLM(
        [
            tool_msg("spotify", {"expression": "Play me some music from spotify"}),
            text_msg("What music should i play?")
        ]
    )
    agent = Agent(chat=fake.chat, registry=build_default_registry(workspace=tmp_path))
    record = run_task(agent, TASK)
    
    assert record["tool_calls"] == [ {'name': 'spotify', 'arguments': {'expression': 'Play me some music from spotify'}}]
    assert record["tool_errors"] == 1

def broken_chat(messages, tools, system):
    raise RuntimeError("API is down")

def test_run_task_records_api_error(tmp_path):
    agent = Agent(chat=broken_chat, registry=build_default_registry(workspace=tmp_path))
    record = run_task(agent, TASK)
    assert record["status"] == "error"
    assert record["passed"] is None
    assert record["tool_calls"] == []
    assert record["tool_errors"] == 0