# Round 3 rerun runbook (issue #44)

What this is: repeat all 18 MiniCPM5-2B `mlx-4bit` runs of the round-2 schedule,
with a fresh `mlx_lm.server` for every run, into `results/aob-pilot-r3/`.
Pre-registered in `PROTOCOL.md` (2026-12-16 entry). Timeout cleanup also changed to terminate the entire agent process group.
Round 3 is complete. Preserve the existing outputs. Use a fresh directory for any new study.

Run every command from the repo root unless a step says otherwise.

## What "9" and "18" mean

One round is 2 models x 2 agents x 3 scenarios x 3 sessions = 36 runs
(`PROTOCOL.md`, "Run count"; `aob/pilot.json`: `models`, `agents`, `scenarios`, `sessions`).

- **9** = runs per model **and agent**: 3 scenarios x 3 sessions. The paper's
  "nine scheduled tool-agent runs" counts the tool agent (`stirrup_no_code`) only.
- **18** = runs per model, both agents (9 tool agent + 9 no-tool baseline `direct_llm`).
  Each session folder holds 6 run records (3 scenarios x 2 agents), for example
  `results/aob-pilot-r2/minicpm5-2b/s1/runs/*.json`.
- **11** = MiniCPM5's round-2 runs with status `timeout` or `error`, out of its 18:
  6 tool agent (3 scenario-3 timeouts, 3 errors) and 5 baseline errors.
  Source: `results/aob-pilot-r2/summary.md` (verdict line, "timeouts or errors 11")
  and the `status` field in `results/aob-pilot-r2/minicpm5-2b/s*/runs/*.json`.
  Paper Table 2 agrees: tool agent 3 completed of 9, no tools 4 completed of 9, so 6 + 5 = 11 incomplete.

No retries are counted: a timed-out run is recorded and never re-run (`PROTOCOL.md`, "Per-run limit").
Round 3 re-runs all 18, not only the 11, so the selection does not depend on round-2 outcomes.

## 1. Prerequisites (check each, about 10 minutes)

1. **Right clone.** Use `~/projects/mlx-model-bench`. The `~/Documents/GitHub` clone is stale.
   The driver uses the venv and weights inside the clone it runs from
   (`.venv-mlxlm/`, `models/`, both git-ignored), so it must be this one.
2. **Source.** The measurements used revision `19fa800d`. Later changes protect
   interrupted runs and defer reading rating keys until ratings exist.
3. **Output.** The commands below document the original experiment. Never run
   them against an existing completed round.
4. **Engine venv and pins** (`AGENTS.md`: `mlx-lm` 0.32.2, `mlx` 0.32.4):
   ```bash
   .venv-mlxlm/bin/python -c "import mlx.core as m, mlx_lm; print(m.__version__, mlx_lm.__version__)"
   ```
   Expect `0.32.4 0.32.2`. If the venv is missing, `aob/run.sh setup` recreates it
   (it also re-runs the AOB checkout, CouchDB start and weight fetch gate).
5. **Weights present and unchanged.** The server loads `models/minicpm5-2b-4bit` (`registry.py`).
   ```bash
   shasum -a 256 models/minicpm5-2b-4bit/model.safetensors
   ```
   Expect `c207798696a4a454e7ac211b25227625466c693335941cee8904fb922f295cc1`
   (`results/minicpm5-2b/p0/mlx-4bit-provenance.json`).
6. **AssetOpsBench** at `~/projects/AssetOpsBench` (`aob/pilot.json` `aob_dir`), pinned commit, with its `.env`:
   ```bash
   git -C ~/projects/AssetOpsBench rev-parse --short HEAD     # expect 7f1c092
   git -C ~/projects/AssetOpsBench status --short             # only uv.lock modified is expected (PROTOCOL.md setup note)
   test -f ~/projects/AssetOpsBench/.env && echo ok           # round-1 fault (a) if missing; content in PROTOCOL.md
   ```
7. **CouchDB** runs in Docker under OrbStack. Start OrbStack, then:
   ```bash
   (cd ~/projects/AssetOpsBench && docker compose -f src/couchdb/docker-compose.yaml up -d)
   curl -s http://localhost:5984/        # must print CouchDB's JSON welcome
   ```
   The driver waits up to 60 s for this URL and stops if it does not answer.
8. **Port 8090 free** (the driver's server port, `aob/pilot.json`):
   ```bash
   lsof -nP -iTCP:8090 -sTCP:LISTEN      # must print nothing
   ```
   A leftover server on 8090 would answer the readiness check in place of the new one; the driver now refuses to start a server while the port answers.
   Also check no agent process is left from an earlier run:
   ```bash
   pgrep -fl 'stirrup-agent|direct-llm-agent'   # must print nothing
   ```
9. **Machine state.** Mains power on, Low Power Mode off (`pmset -g | grep lowpowermode` shows 0),
   other apps closed. CouchDB/OrbStack stays open (it is part of the system under test).
   Power and Low Power Mode are recorded before and after every run, warnings are reported, not used to drop runs.
10. **Free disk.** `df -h ~`. The committed round-2 results are under 1 MB; logs stay local.
    Round-2 MiniCPM5 run records show 1.3 to 2.2 GB of swap in use, so keep several GB free.

## 2. Run

```bash
python3 -m unittest discover -s tests
```
Offline test suite. Must end with `OK` (282 tests before measurement). Do not start the run if it fails.

```bash
aob/run.sh sessions --model minicpm5-2b --server-per-run --out results/aob-pilot-r3
```
- `aob/run.sh`: runs `aob/driver.py` under `caffeinate -dims` (no display, idle or system sleep)
  with `.venv-mlxlm/bin/python`. It is the same as the protocol's
  `python3 aob/driver.py sessions ...` plus sleep prevention; the driver itself is stdlib-only,
  so either interpreter works, and the server always runs from `.venv-mlxlm`.
- `sessions`: the pre-registered schedule. First the IoT gate (loads scenario 3, calls
  `asset_detail('MAIN', 'Chiller 6')`, writes `iot_gate.json`, aborts the round if it fails),
  then sessions s1, s2, s3 in `driver.py plan` order.
- `--model minicpm5-2b`: skip LFM2.5 (not re-run in round 3).
- `--server-per-run`: start a new `mlx_lm.server` before each run and stop it after.
  Each run record gets `"server_per_run": true`.
- `--out results/aob-pilot-r3`: the round-3 folder. The driver refuses `aob-pilot` and `aob-pilot-r2` with this flag.

Leave the lid open and the Mac on power until it prints `sessions done`.

```bash
aob/run.sh score --out results/aob-pilot-r3
```
- `score`: AOB's unmodified `static_json` evaluator on each session's trajectories
  (writes `minicpm5-2b/s*/reports/_aggregate.json`), then `aob/analyze.py`, which writes
  `summary.json`, `summary.md`, and a blank blinded sheet `ratings_blind.csv` + `ratings_key.json`.
  A session with no trajectories at all gets no `reports/` folder; its runs count as not passed.

```bash
python3 aob/analyze.py --extract-evidence results/aob-pilot-r3
```
Applies the post-hoc `not_measured_server_dead` label as in round 2: reads the git-ignored
`logs/` once, writes `server_dead_evidence.json` (an entry for every run that did not finish),
then regenerates `summary.md` and prints it. With a fresh server per run it is expected to label nothing.
Do not open `ratings_key.json`.

## 3. Duration and progress

- **Expected 1 to 2.5 hours; hard ceiling about 4.5 hours.** Basis: in round 2
  (`results/aob-pilot-r2/minicpm5-2b/s*/runs/*.json`, `wall_s`) MiniCPM5's three
  scenario-3 tool runs each hit the 900 s limit (45 min together), its other completed
  tool runs took 71 to 192 s and its baseline runs 2 to 4 s; its 18 runs summed to 56 min,
  shortened by the cascade errors. Runs that errored in round 2 may now run longer.
  Every run is capped at 900 s, so 18 runs cannot exceed 4.5 hours plus a few seconds per run
  for server start (about 2 s in round 2), stop (3 s) and scenario reload.
- **Progress:** `tail -f results/aob-pilot-r3/logs/driver.txt`. Each finished run prints
  `minicpm5-2b/sN/<run_id>: done|timeout|error in <s>s`. Count finished runs:
  `ls results/aob-pilot-r3/minicpm5-2b/s*/runs/*.json | wc -l` (18 at the end).

## 4. If it crashes or is interrupted

The stage is resumable: a run with a record whose status is `done`, `timeout` or `error`
is skipped (`driver.py`, `recorded()`), and no server is started for it.

Inspect the port, agent processes, records, trajectories and logs before resuming.
Only stop processes confirmed to belong to the interrupted run. Preserve any
partial evidence. If a trial began without a final record, document it and
stop for a protocol decision. Do not retry it. A clean interruption between
trials can resume with the same schedule, server mode, model and output path.
The driver saves subsequent IoT checks separately.

## 5. Sanity checks before committing

The driver kills the whole agent process group on a timeout (PROTOCOL.md, 2026-12-16 harness fix).
As a backstop, check during and after the stage that no agent is left:

```bash
pgrep -fl 'stirrup-agent|direct-llm-agent'   # between runs and at the end: must print nothing
ls results/aob-pilot-r3/minicpm5-2b/s*/runs/*.json | wc -l                 # 18
ls results/aob-pilot-r3/logs/*-server.txt | wc -l                          # 18 (one per run, local only)
ls results/aob-pilot-r3                                                    # no lfm2.5-8b-a1b folder
python3 -c "import json;print(json.load(open('results/aob-pilot-r3/iot_gate.json'))['ok'])"   # True
python3 - <<'EOF'
import json, glob
recs = [json.load(open(p)) for p in sorted(glob.glob("results/aob-pilot-r3/minicpm5-2b/s*/runs/*.json"))]
print(len(recs), "records; server_per_run on all:", all(r["server"].get("server_per_run") for r in recs))
print("checkpoint:", {r["checkpoint"] for r in recs}, "model:", {r["model"] for r in recs})
for r in recs: print(r["session"], r["run_id"], r["status"], r["wall_s"])
EOF
```
Expect 18 records, `server_per_run` true on all, checkpoint `{'mlx-4bit'}`, model `{'minicpm5-2b'}`.
Then read `results/aob-pilot-r3/summary.md`: one `minicpm5-2b` verdict line, 6 rows in the table.

## 6. Evidence handoff

Keep the raw round, logs, rating sheet and key private. Never stage the round
directory. The [matched records](../paper/aaai27-b2/review-20261221/matched.json)
contain the reviewed export. See [the evidence appendix](../paper/aaai27-b2/EVIDENCE.md#reviewer-experiments-2026-12-21)
for the comparison. Effort remains unrated. System snapshots do not establish
peak server memory.
