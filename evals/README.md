# Evaluation log

This file is the lab notebook for Phase 2. Every number in the article should trace back to a file in `evals/results/` and a commit listed here. If a claim can't be traced, it doesn't go in the article.

## How to reproduce

```bash
pip install -e ".[dev]"
cp .env.example .env            # set ENDPOINT, MODEL, API_KEY
pytest                          # graders, loop and tools, no model needed
python -m miniharness.evals.runner                         # baseline prompt, 10 trials, MODEL from .env
python -m miniharness.evals.runner --prompt no_questions --trials 20
python -m miniharness.evals.runner --model claude-haiku-5-5
```

Results are written to `evals/results/<timestamp>.jsonl`, one line per trial. Commit before running: the runner warns if there are uncommitted changes, and each record stores `git_dirty`.

## Progress

| Step | Change | Status | Commit |
|---|---|---|---|
| 1 | Record tool calls, prompt variant and run settings in each result | done | `3b9d820`, `97765ef`, + 1e tests |
| 2 | Tighten graders (check behaviour, not just text) | todo | |
| 3 | Timeouts and a calculator that can't hang | todo | |
| 4 | Add 4–6 tasks, including trap tasks | todo | |
| 5 | Re-run the prompt experiment with more trials | todo | |
| 6 | Same suite on a second model | todo | |

Steps 1–4 change *how* we measure. Steps 5–6 are the measurements. Nothing from before step 4 is compared against anything after it.

---

## v0: exploratory runs (2026-12-01, commit `cf3f4cd`)

**Setup:** 4 tasks, `contains` and `number` graders, model `google/gemma-4-e4b` in LM Studio, server-default temperature, 1 to 10 trials per run.

| Results file | Trials | calc_01 | file_01 | file_02 | chain_01 | Prompt* |
|---|---|---|---|---|---|---|
| `20261201-160025.jsonl` | 1 | 1/1 | 0/1 | n/a | 1/1 | baseline |
| `20261201-160544.jsonl` | 5 | 5/5 | 3/5 | n/a | 5/5 | baseline |
| `20261201-161029.jsonl` | 5 | 5/5 | 1/5 | 5/5 | 5/5 | baseline |
| `20261201-162304.jsonl` | 10 | 10/10 | 2/10 | 10/10 | 6/10 | + "read_file first" line |
| `20261201-162939.jsonl` | 10 | 10/10 | 5/10 | 10/10 | 10/10 | baseline |

\* The prompt column comes from `NOTES.md`, **not from the data**. The result files don't record which system prompt was used. This was the first gap to fix (step 1).

**What v0 suggested**

- `file_01` ("Who wrote notes.txt?") fails far more often than `file_02` ("Read notes.txt and tell me who wrote it."). The model tends to ask the user instead of using `read_file`.
- Adding "If the user mentions a file, call `read_file` … before asking any questions" did not help `file_01` (2/10), and `chain_01` dropped to 6/10. I reverted it.

**Why v0 is not evidence**

1. **The prompt isn't recorded.** The comparison above depends on my notes, not on the data.
2. **Loose graders.** `contains("Edwin")` passes "I'm not sure if Edwin wrote it". `number` passes if the expected number appears anywhere in the answer. `calc_01` passes even when the model does the arithmetic itself, against the system prompt.
3. **No trace.** Without tool calls in the results, I can't tell *why* a trial failed.
4. **Small n.** At 10 trials, a 95% interval around 50% is roughly ±30 points. Only very large gaps (like `chain_01` 6/10 vs 10/10) mean much.
5. **Uncontrolled settings.** Temperature was the server default and wasn't recorded.

---

## v1: (step 1) recording what happened

**Goal:** every line in a results file answers *which model, which prompt, what settings, which code, and what did the agent actually do?* without relying on my notes. This closes v0 gaps 1, 3 and 5.

**What each record now contains:**

| Field | What it answers | Added in |
|---|---|---|
| `prompt_variant` | Which named system prompt (`baseline`, `read_file_first`, `no_questions`) | 1a, 1d |
| `prompt_sha` | First 8 hex chars of the SHA-256 of the exact prompt text. Changes if the text is edited under the same name | 1d |
| `tool_calls` | Every tool the agent called, with its arguments, in order | 1c |
| `tool_errors` | How many tool calls came back with `is_error` | 1c |
| `model` | Model id (overridable with `--model`) | 1d |
| `anthropic_sdk` | SDK version, which fixes the API version (see the temperature finding below) | 1d |
| `max_tokens`, `max_steps` | Limits the run used | 1d |
| `git_commit`, `git_dirty` | Which code ran, and whether it had uncommitted changes | 1d |

**Prompt variants** (`src/miniharness/agent/prompts.py`): each variant is the baseline plus **one** extra line, so a score change has one possible cause. `test_prompts.py` enforces this: every variant starts with the baseline, and no two are identical.

**Tests:** 26 → 30. New: `test_prompts.py` (1) and `test_runner.py` (3):

| Test | Checks | Would have caught |
|---|---|---|
| `test_run_task_records_tool_calls` | Calls are recorded with name **and** arguments | Recording only names, or wrong arguments |
| `test_run_task_counts_tool_errors` | A call to a nonexistent tool counts as 1 error and still appears in the trace | The `m is None` bug from 1c (verified by putting the bug back) |
| `test_run_task_records_api_error` | An API failure gives `status: "error"`, `passed: None`, and an empty trace | The error branch using `trace` before it exists (verified the same way) |

Each test was also checked to **fail** when its expectation is wrong. `test_run_task_records_tool_calls` alone could not catch the `tool_errors` bug, because the bug always returns 0 and that test expects 0. You need a test where the right answer and the buggy answer differ.

**Smoke run:** `20261202-133348.jsonl` (1 trial per task, `google/gemma-4-e4b`, `baseline`, prompt_sha `9b40b7cc`, commit `97765ef`, `git_dirty: false`). This only checks that recording works; it is not a result.

| Task | Passed | `tool_calls` |
|---|---|---|
| calc_01 | yes | `calculator("1234 * 5678 - 99")` |
| file_01 | no | `[]` |
| chain_01 | yes | `read_file("prices.txt")`, `calculator("14 + 37 + 85")` |
| file_02 | yes | `read_file("notes.txt")` |

`file_01` failing with `tool_calls: []` shows the trace doing its job: the agent **never tried** to read the file. That's a different failure from calling `read_file` with a bad path (`tool_errors > 0`), and it needs a different fix: the prompt, not the tool.

### Finding: temperature can't be set any more (2026-12-02)

Step 1b set `temperature` explicitly so runs would be reproducible. The first two runs after that (`20261202-104400.jsonl`, `20261202-105504.jsonl`, commit `3b9d820`) failed on **all 40 trials each**:

```
TypeError: Messages.create() got an unexpected keyword argument 'temperature'
```

**Cause:** Anthropic Python SDK 2.9 sends API version `2026-10-21`. That version removes `temperature`, `top_p` and `top_k` from the Messages API: sending them returns a 400 on every model, even at the default value of 1.0, and the SDK no longer accepts the argument. There is no replacement; requests sample with the model's defaults. ([migration guide](https://platform.claude.com/docs/en/api/migration-2026-10-21))

**What changed:**
- `temperature` was removed from `llm.chat`, `config.py` and `.env.example`.
- Each record now stores `anthropic_sdk` (the SDK version, which fixes the API version) instead of a temperature that wasn't actually sent.
- `pyproject.toml` now requires `anthropic>=2.9`.

**What this means for the results:**
- **Claude models:** sampling is the model default and can't be changed. Comparisons between Claude runs are fair, but you can't make them less random.
- **Local models (LM Studio):** sampling comes from the settings in LM Studio itself. Write down the temperature shown in LM Studio for every run you report (see the run table below).

**Why the eval held up:** each failed trial was recorded as `status: "error"`, `passed: null`, not as a wrong answer. The summary showed 0 graded and 40 errors, so nobody would mistake it for "the model scored 0%". This is the "error vs wrong" rule from v0 working as intended.

## Final results

_To be written after steps 5 and 6. Will include: model, prompt variant, temperature, trials per task, pass rate with 95% Wilson interval, results file and commit._

## Known limitations

_Filled in as we go._

## Mistakes I made along the way

Bugs I wrote while building this, and what each one would have done to the results.

| Step | Mistake | What would have happened | Caught by |
|---|---|---|---|
| 1a | Prompt variants stored as empty strings `""` | The agent runs with **no system prompt**. No crash, just wrong numbers | Code review |
| 1a | Wrapped the prompt dict in an f-string `f"""{ ... }"""` | `ValueError` on import. Since `loop.py` imports this file, the whole package broke | Running it |
| 1a | `no_questions` replaced the prompt instead of adding a line | Two changes at once, so a score change couldn't be explained | Code review, then a test |
| 1a | Test `assert len(set(PROMPTS.values()))` | Always true, so the test could never fail | Code review |
| 1b | `TEMPERATURE = os.getenv("TEMPERATURE")` | `None` if unset (server default again), the string `"1.0"` if set (API expects a number) | Code review |
| 1c | Wrote `extract_trace` in a test file instead of `runner.py` | The runner keeps its empty stub, so nothing is recorded | Code review |
| 1c | `if m is None and m.is_error` | `m` is never `None`, so `tool_errors` is **always 0**. Every run looks error-free | Fake run with a bad tool call |
| 1c | `m.tool_result is not None and m.is_error` | `AttributeError` (`is_error` is on `ToolResult`, not `Message`) | Fake run (crashed) |
| 1c | `trace.tool_calls` on a dict | `AttributeError` on every graded trial | Fake run (crashed) |
| 1c | Error branch used `trace`, which only exists when the model call succeeded | One API failure would crash the **whole eval run** instead of being recorded as `status: "error"` | Code review |
| 1e | An empty `src/tests/__init__.py` appeared | `tests` became a package, `from fakes import ...` failed, and **every** test file using fakes broke | Full `pytest` run |
| 1e | Expected `tool_calls == [{"expression": "2+2"}]` (only the arguments) | Test fails, but the expectation was wrong, not the code | Reading pytest's diff |
| 1e | `chat=broken_chat()` and then `chat=chat.chat` | Called the function instead of passing it; then treated a function like an object | Test errors |

Lesson: most of these fail **silently**. An eval that gives wrong numbers without crashing is worse than one that crashes.
