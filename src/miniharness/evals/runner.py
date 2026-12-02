import argparse
from importlib.metadata import version
import hashlib
import json
import subprocess
from datetime import datetime
from functools import partial
from pathlib import Path

from miniharness.agent.prompts import PROMPTS
from miniharness.config import MAX_STEPS, MAX_TOKENS, MODEL, PROJECT_ROOT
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
            "tool_calls":[],
            "tool_errors":0
        }
    trace = extract_trace(result)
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
        "tool_calls":trace["tool_calls"],
        "tool_errors":trace["tool_errors"]
    }

def extract_trace(result) -> dict:
    tool_calls = []
    tool_errors = 0
    for m in result.messages:
        for call in m.tool_calls:
            tool_calls.append({"name":call.name,"arguments":call.arguments})
        if m.tool_result is not None and m.tool_result.is_error:
            tool_errors +=1
    return {"tool_calls": tool_calls, "tool_errors": tool_errors}     
    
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
    
def git_info() -> dict:
    """Which code produced these results. `git_dirty` = uncommitted changes existed."""
    def git(*args: str) -> str:
        try:
            out = subprocess.run(["git", *args], cwd=PROJECT_ROOT,
                                 capture_output=True, text=True)
            return out.stdout.strip()
        except OSError:              # git not installed
            return ""

    return {
        "git_commit": git("rev-parse", "--short", "HEAD") or None,
        "git_dirty": bool(git("status", "--porcelain")),
    }


def run_settings(model: str, prompt_variant: str) -> dict:
    """Everything needed to say *what* was run. Added to every record."""
    prompt = PROMPTS[prompt_variant]
    return {
        "model": model,
        "prompt_variant": prompt_variant,
        # changes if the prompt text is edited, even when the name stays the same
        "prompt_sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8],
        # SDK 2.9+ sends API version 2026-10-21, which has no temperature/top_p/top_k:
        # sampling is the server default, so record the SDK version instead
        "anthropic_sdk": version("anthropic"),
        "max_tokens": MAX_TOKENS,
        "max_steps": MAX_STEPS,
        **git_info(),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the eval suite against a real model.")
    parser.add_argument("--prompt", default="baseline", choices=sorted(PROMPTS),
                        help="which system prompt variant to use")
    parser.add_argument("--trials", type=int, default=10, help="trials per task")
    parser.add_argument("--model", default=MODEL, help="model id (default: MODEL from .env)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    from miniharness import llm      # imported here so tests don't need an API key

    args = parse_args(argv)
    evals = PROJECT_ROOT / "evals"
    settings = run_settings(args.model, args.prompt)

    if settings["git_dirty"]:
        print("WARNING: uncommitted changes. git_commit won't match the code that ran.")

    def make_agent():
        registry = build_default_registry(workspace=evals / "fixtures" / "workspace")
        chat = partial(llm.chat, model=args.model)
        return Agent(chat=chat, registry=registry, system=PROMPTS[args.prompt])

    tasks = load_tasks(evals / "tasks.jsonl")
    records = run_all(make_agent, tasks, trials=args.trials)

    for record in records:
        record.update(settings)
        print(record["id"], record["status"], record["passed"], record["reason"])

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    save_results(records, evals / "results" / f"{stamp}.jsonl")
    print_summary(summarize(records))


if __name__ == "__main__":
    main()