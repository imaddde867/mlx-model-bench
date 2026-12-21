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
- 2026-12-04, after round 1 (36 runs, committed as recorded in `32ec46a`): round 1 had two environment faults.
  (a) The MCP servers got no CouchDB credentials. Stirrup starts them through the MCP stdio client, which passes only a default environment (PATH, HOME, ...), and AOB's `.env` was missing (setup step `cp .env.public .env`, `INSTRUCTIONS.md:57`, was not done). `iot` has no fallback credentials, so every `iot` call returned "the data source does not exist or is unreachable"; scenario 3 could not be passed by any agent. `wo` falls back to admin/password and worked.
  (b) `mlx_lm.server` ran with its default ten-sequence prompt cache (terminology corrected 2026-12-21). For MiniCPM5 it reached 10 sequences = 9.74 GB, then a Metal out-of-memory error killed the generation thread; the server kept answering 404 "generation thread died", so every later run in that session errored (13 of MiniCPM5's 18 runs, all three sessions).
  Round 2 fixes only these two, with no other change: AOB `.env` created (below), and the server started with `--prompt-cache-size 1` for both models. Round 2 also adds a pre-run gate: scenario 3 is loaded and `asset_detail('MAIN', 'Chiller 6')` is called through AOB's own Stirrup MCP config (same stdio launch and default environment as the agent); the result is saved and the round aborts if it fails. Round 2 writes to `results/aob-pilot-r2/` and is the primary result; round 1 is reported as the environment-fault round. Blind rating sheets are generated per round with a per-round shuffle seed. LFM2.5's scenario-2 failures (correct value, no `finish` call before the 30-turn limit) are model behaviour and stay as they are.
  `~/projects/AssetOpsBench/.env` (git-ignored by AOB), key omitted:
  ```
  COUCHDB_URL=http://localhost:5984
  COUCHDB_USERNAME=admin
  COUCHDB_PASSWORD=password
  IOT_DBNAME=iot
  WO_DBNAME=workorder
  FAILURE_CODE_DBNAME=failure_code
  TOKENROUTER_BASE_URL=http://127.0.0.1:8090/v1
  TOKENROUTER_API_KEY=<placeholder, not a real key>
  ```
- 2026-12-04, after round 2 (36 runs in `results/aob-pilot-r2/`, committed as recorded; the IoT gate passed, `iot_gate.json`). Results as scored by the pre-registered rules (`summary.md`): LFM2.5-8B-A1B device rung met, tool agent 3/9 passed (required tools executed in 6/9), no-tool baseline 0/9, 0 timeouts or errors. MiniCPM5-2B device rung not met, tool agent 3/9 (tools executed in 3/9), baseline 0/9, 11 timeouts or errors, 2/6 unstable cells.
  A third environment fault was found. In each MiniCPM5 session the scenario-3 tool run timed out at 900 s with a ~53k-token context. The driver killed the client, but `mlx_lm.server` kept prefilling the killed request; the next request was batched alongside it, Metal ran out of memory, the generation thread died, and the remaining runs in that session got 404 "generation thread died" (server logs `logs/minicpm5-2b-s*-server.txt`, git-ignored; the prompt cache held 1 sequence, so the round-2 cap did not cause it). 8 of the 11 errors follow a timeout this way: the first run after the timeout fails after 86-89 s, the later ones within 8 s.
  Post-hoc label, added after seeing round 2 and not part of the pre-registered rules: `analyze.py` marks a run `not_measured_server_dead` when it errored, came after a timed-out run in the same model session, and failed within 10 s with the 404 in its client log. This labels 5 runs (s2 `stirrup_no_code_1`; s3 `direct_llm_1`, `direct_llm_2`, `stirrup_no_code_1`, `stirrup_no_code_2`). The pre-registered verdicts stay primary in `summary.md`; the post-hoc counts are shown beside them, marked as post hoc.
  Stopping rule, recorded now, after round 2: no further rounds before the paper submission. Round 2 is the reported result.
- 2026-12-05, before any rating: Items with no recorded trajectory are scored 3 (start over: no output). The paper reports the effort distribution over completed runs; incomplete runs are counted separately.
- 2026-12-06: Round 1 sheet left unrated: round 1 is the environment-fault round; correction effort is reported for round 2, the primary round.
- 2026-12-16, after the paper's acceptance, before any round-3 run (issue #44): reviewer W5Wp asked for the runs affected by the timeout cascade to be repeated with a fresh server per request, to separate tasks MiniCPM5 cannot finish from failures carried over from an earlier timeout. Round 3 is that repeat and is pre-registered here.
  Scope: all 18 MiniCPM5-2B `mlx-4bit` runs of the round-2 schedule (3 sessions x 3 scenarios x 2 agents), not only the 11 incomplete ones, so the selection does not depend on round-2 outcomes. LFM2.5 is not re-run (0 incomplete runs in round 2).
  Change from round 2, and the only one: `driver.py sessions --server-per-run` starts a new `mlx_lm.server` before every run and stops it after (`server_per_run: true` in each run record; one server log per run). A run is one agent invocation and sends many requests to its server; the restart is between runs, not between requests inside a run. Everything else stays as in round 2: AOB commit `7f1c092`, same checkpoint and weight hashes, `--prompt-cache-size 1`, temperature 0, 900 s limit, same order (`driver.py plan`), IoT gate before the round, unmodified `static_json` scorer, same pre-registered verdict rules.
  Output: `results/aob-pilot-r3/` (the driver refuses the round-1 and round-2 folders). Round 3 is reported separately from round 2 and never pooled; round 2 stays the primary pilot result as submitted. The post-hoc `not_measured_server_dead` label is applied as in round 2; with a fresh server per run it is expected to label nothing, and any run it does label is reported.
  Command: `python3 aob/driver.py sessions --model minicpm5-2b --server-per-run --out results/aob-pilot-r3`, then `python3 aob/driver.py score --out results/aob-pilot-r3`. Step-by-step operator runbook: [RERUN-r3.md](RERUN-r3.md).
- 2026-12-16, same day, still before any round-3 run: harness fix found in review of PR #49. The 900 s timeout killed only the `uv run` process, and `uv` starts the agent as a child, so a timed-out agent could survive and send requests to the next run's fresh server, the carry-over round 3 is meant to remove. `driver.run` now starts every command in its own process group and, on timeout or interrupt, sends SIGTERM then SIGKILL to the whole group. This changes nothing before a timeout fires, so run outcomes and the timeout status are decided exactly as in round 2. Rounds 1 and 2 ran without it; a surviving agent there is one more possible source of the round-2 cascade, noted, not tested.
