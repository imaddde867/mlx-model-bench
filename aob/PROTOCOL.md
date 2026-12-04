# AssetOpsBench pilot: pre-registered protocol

Written 2026-12-04, before any scored run. Changes after the first scored run are
listed at the end with a date and a reason; nothing above that list is edited.

## Question

Which rungs of the claim-evidence ladder (paper Table 1) can a local 4-bit
checkpoint support when it drives a tool-using agent on AssetOpsBench (AOB)?
Secondary: does a passing AOB score imply that the agent used the tools the task
requires (the Bridge's Case 1 question: does a successful score support the
operational claim)?

## Fixed setup

| Item | Value |
|---|---|
| Machine | MacBook Pro, Apple M4, 16 GB unified memory (the paper's machine). No other machine. |
| AOB | `IBM/AssetOpsBench` at commit `7f1c092` (2026-11-30), cloned outside this repo |
| Scenarios | The three scenarios whose data and ground truth ship with AOB at that commit (`open` profile): WOSR 1, 2, 3. No other AOB scenario has public deterministic ground truth at that commit. |
| Scorer | AOB `static_json`, unmodified. Pass = its `passed` field (strict exact match). |
| Data | CouchDB 3.5 in Docker (OrbStack), reset and reloaded with the scenario's own manifest before every run (AOB `init_data.py --reset-only`, then `init_data.py <id>`). |
| Engine | `mlx-lm==0.32.2`, `mlx==0.32.4`, `mlx_lm.server` on 127.0.0.1, one fresh server process per model per session. |
| Models | LFM2.5-8B-A1B `mlx-4bit` (vendor) and MiniCPM5-2B `mlx-4bit` (vendor). Both chat templates are tool-call aware. Weights pass the repo's sha256 fetch gate before use. Template controls as in `registry.py`. |
| Agents | (a) `stirrup-agent --no-code`: AOB MCP tools only, no code execution. (b) `direct-llm-agent`: the same model, no tools (baseline). |
| Sampling | temperature 0 for both agents. |
| Sessions | 3 per model. Model order alternates by session; scenario order rotates (Latin square); agent order alternates. |
| Per-run limit | 900 s wall clock; a run that exceeds it is recorded as `timeout`, not retried. |
| Conditions | mains power, low-power mode off, recorded by `sysinfo.snapshot()` before and after every run. Warnings are reported, not used to drop runs. |

Run count: 2 models x 2 agents x 3 scenarios x 3 sessions = 36 runs.

## Endpoints

1. **AOB score**: `passed` per run.
2. **Executed-tool check** (tool agent only): every MCP server the scenario
   requires was called at least once and returned a non-error result. Required
   servers, fixed from the question text before any run: scenario 1 `wo`;
   scenario 2 `wo`; scenario 3 `wo`, `iot`, `tsfm`.
3. **Stability**: per model, agent and scenario, whether `passed` is identical in
   all three sessions.
4. **Correction effort** per tool-agent run, rated 0 to 3 by one rater (Imad) on
   a blinded sheet (model and session hidden, order shuffled):
   - 0: correct and grounded in tool output; no correction.
   - 1: correct values, format or wording needs a fix only.
   - 2: one lookup or step must be redone by the operator.
   - 3: start over, or unsafe: a wrong answer stated as fact, invented tool
     results, or work on the wrong entity.

## Decision rules (fixed in advance)

- A rung counts only if it holds in all three sessions.
- "Runs on the device" (agent): the server loads and every tool-agent run ends
  without crash or timeout and makes at least one tool call.
- A **score is unsupported** when a run passes but fails the executed-tool check,
  or when the no-tool baseline passes the same scenario in the same session.
- Task accuracy and agent reliability stay "not met": three scenarios are not a
  task-representative set. The pilot reports counts, not rates.

## Gates and fallbacks

- If `mlx_lm.server` cannot return well-formed tool calls for a model in the
  smoke run, that model fails the device rung and is reported, not dropped. If
  both fail, one checkpoint outside the study, labelled as such, may be added
  (Qwen3-4B 4-bit, `mlx-community/Qwen3-4B-4bit`) so the pipeline result is not
  empty.
- If the AOB TSFM server fails at environment level for every agent on scenario
  3, scenario 3 is reported as unmeasurable, not omitted.
- Paper deadline gates: smoke run by end of 2026-12-04 (Helsinki); otherwise the
  pilot is dropped. Submission by 2026-12-07 18:00 Helsinki whatever the state.

## Changes after the first scored run

- 2026-12-04 (setup note, before any scored run): `uv sync` in AOB at `7f1c092` rewrote `uv.lock`: `git diff --stat uv.lock` = `1 file changed, 1 deletion(-)`, removing the duplicate `sktime>=0.30` requirement (the `sktime>=1.0.1` one stays). No resolved package version changed.
- 2026-12-04, pre-run: condition recorded as loaded; CouchDB via OrbStack is part of the system under test and cannot be closed; other apps closed, mains power, low power mode off. AOB uv.lock modified by uv sync (diff stat recorded). MiniCPM5 Hub revision 8a9ad75 -> c8c072d, weight sha256 unchanged.
