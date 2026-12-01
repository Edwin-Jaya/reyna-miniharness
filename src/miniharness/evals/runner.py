import json
from pathlib import Path
from datetime import datetime
from miniharness.config import MODEL, PROJECT_ROOT
from miniharness.tools import build_default_registry
from miniharness.agent.loop import Agent
from miniharness.evals.graders import GRADERS
from miniharness.evals.report import print_summary, summarize

def load_tasks(path: Path) -> list[dict]:
    tasks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            tasks.append(json.loads(line))
    return tasks

def run_task(agent: Agent, task: dict) -> dict:
    try:
        result = agent.run_detailed(task["prompt"])       # 1. ask the agent
    except Exception as e:
        return {
            "id": task["id"],
            "category": task["category"],
            "status": "error",
            "passed": None,
            "reason": f"{type(e).__name__}: {e}",
            "answer": "",
            "steps": None,
            "stop_reason": None,
        }
    grader = GRADERS[task["grader"]]                  # 2. pick the grader
    passed, reason = grader(result, task)            # 3. grade the answer

    return {
        "id": task["id"],
        "category": task["category"],
        "status": "graded",
        "passed": passed,
        "reason": reason,
        "answer": result.answer,
        "steps": result.steps,
        "stop_reason": result.stop_reason,
    }
    
def run_all(make_agent, tasks: list[dict], trials: int = 3) -> list[dict]:
    records = []
    for task in tasks:
        for trial in range(1, trials + 1):
            agent = make_agent()             # a fresh agent every time
            record = run_task(agent, task)
            record["trial"] = trial          # remember which attempt this was
            records.append(record)
    return records


def save_results(records: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)    # make the folder if needed
    lines = []
    for record in records:
        lines.append(json.dumps(record))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    
def main() -> None:
    from miniharness import llm      # imported here so tests don't need an API key

    evals = PROJECT_ROOT / "evals"

    def make_agent():
        registry = build_default_registry(workspace=evals / "fixtures" / "workspace")
        return Agent(chat=llm.chat, registry=registry)

    tasks = load_tasks(evals / "tasks.jsonl")
    records = run_all(make_agent, tasks, trials=10)

    for record in records:
        record["model"] = MODEL
        print(record["id"], record["status"], record["passed"], record["reason"])

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    save_results(records, evals / "results" / f"{stamp}.jsonl")
    print_summary(summarize(records))


if __name__ == "__main__":
    main()