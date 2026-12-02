# Evaluation log

This file is the lab notebook for Phase 2. Every number in the article should trace back to a file in `evals/results/` and a commit listed here. If a claim can't be traced, it doesn't go in the article.

## How to reproduce

```bash
pip install -e ".[dev]"
cp .env.example .env            # set ENDPOINT, MODEL, API_KEY
pytest                          # graders, loop and tools, no model needed
python -m miniharness.evals.runner
```

Results are written to `evals/results/<timestamp>.jsonl`, one line per trial.

## Progress

| Step | Change | Status | Commit |
|---|---|---|---|
| 1 | Record tool calls, prompt variant and run settings in each result | in progress | |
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

_To be written when step 1 lands._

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

Lesson: most of these fail **silently**. An eval that gives wrong numbers without crashing is worse than one that crashes.
