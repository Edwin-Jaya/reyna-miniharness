# What we built: the evaluation

## The big idea

- **Harness:** lets the AI *do* tasks (Phase 1, done before).
- **Evaluation:** measures *how well* it does them (Phase 2, this work).

It works like an exam: give the agent questions, grade its answers, count the score.

```
tasks.jsonl → agent answers → grader checks → results saved → summary printed
```

## What we did, step by step

| Step | What | Where | Why |
|---|---|---|---|
| 1 | `run_detailed()` returns a `RunResult` | `agent/loop.py`, `schemas.py` | `run()` only gave text. We also need messages, steps and stop reason. |
| 2 | The workspace can be swapped | `tools/read_file.py`, `tools/__init__.py` | Every eval run reads the same test files. |
| 3 | Wrote 4 tasks and 2 files | `evals/tasks.jsonl`, `evals/fixtures/workspace/` | The exam questions, with known answers. |
| 4 | Two graders: `contains` and `number` | `evals/graders.py` | Decide right or wrong, and why. |
| 5 | The runner | `evals/runner.py` | Loads, runs, grades, repeats and saves. |
| 6 | The report | `evals/report.py` | Counts the score for each task. |
| 7 | Ran it on a real model | `evals/results/` | Found a weakness and tested a fix. |

Code paths are inside `src/miniharness/`. `evals/tasks.jsonl`, `evals/fixtures/` and `evals/results/` are in the project root.

Tests went from **15 to 26**. They cover steps 1, 2 and 4. `runner.py` and `report.py` don't have tests yet.

## The main functions

| Function | In simple words |
|---|---|
| `run_detailed(task)` | Run the agent and report what happened |
| `contains(result, task)` | Is the expected text in the answer? |
| `number(result, task)` | Is the expected number in the answer? (ignores commas) |
| `load_tasks(path)` | Text file → list of dicts |
| `run_task(agent, task)` | Ask, pick the grader, grade |
| `run_all(make_agent, tasks, trials)` | Run every task several times |
| `save_results(records, path)` | List of dicts → text file |
| `summarize(records)` | Count passes and errors for each task |

## What we found (model: google/gemma-4-e4b)

| Task | Question | Original prompt | With the new line |
|---|---|---|---|
| `calc_01` | What is 1234 * 5678 - 99? | 21/21 | 10/10 |
| `file_01` | Who wrote notes.txt? | 9/21 | 2/10 |
| `file_02` | Read notes.txt and tell me who wrote it. | 15/15 | 10/10 |
| `chain_01` | What is the total of all prices in prices.txt? | 21/21 | 6/10 |

The line we tried, added at the end of the system prompt:

> If the user mentions a file, call `read_file` with that name before asking any questions.

1. **A clearer question works better.** `file_02` always passed, but `file_01` often failed.
2. **The weakness:** the model often asks the user instead of using its tools.
3. **We rejected the new line.** It didn't fix `file_01`, and `chain_01` dropped. After removing it, `chain_01` went back to 10/10.

These are small samples, so small differences can be luck.

## Lessons to remember

- You can't evaluate what you don't record.
- The agent sees the question. Only the grader sees the answer.
- One run is an anecdote. Run several times.
- One total score can hide a weak task.
- An API error is not a wrong answer (`passed` is `None`, not `False`).
- A test only matters if it can fail.
- Change one thing at a time: baseline → change → compare → undo → confirm.

## How to run it

```
conda activate prod-ml
python -m miniharness.evals.runner   # real eval (start LM Studio first)
pytest                               # code tests, no real model
```

## What's left

- [ ] Try another prompt: `Nobody can answer questions. Use your tools to finish the task yourself.`
- [ ] Fix the calculator hang: `(((9**100)**100)**100)**100`
- [ ] Check for answers cut off by the token limit
- [ ] Save tool calls in the results, to see *why* something failed
- [ ] Add safety, missing-file and no-tool tasks, with their graders
- [ ] Add tests for `runner.py` and `report.py`
- [ ] Update the README
