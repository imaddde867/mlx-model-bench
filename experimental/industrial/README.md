# Industrial agent experiment on the M4

Results of the measured batch are in [RESULTS.md](RESULTS.md) (draft). The redacted
record of every attempt is in [evidence/](evidence/README.md).

Read the [prospective protocol](PROTOCOL.md) before smoke testing. The
[upstream pipeline check](PIPELINE.md) is a separate experiment. It uses
real FastMCP tools with fixture-backed reads. The controlled MLX study uses
synthetic records and a transparent threshold detector. All three arms
use the same bounded harness, and the tool arms use native tool calls. Raw is an exact-name interface, not
a reproduction of the historical Stirrup agent. The study does not require
CouchDB, Harbor, a network connection or API credentials.

## Qualify the Mac

Use the existing project clone with .venv-mlxlm and both vendor 4-bit
checkpoints. Commit or preserve any local changes before switching branches.
Do not reset the clone. From the repository root run

```bash
git fetch origin research/industrial-study
git switch research/industrial-study
git status --short --branch
py=.venv-mlxlm/bin/python
"$py" -m unittest discover -s tests
"$py" -m experimental.industrial check
"$py" -m experimental.industrial qualify
```

Stop on any failure. The check runs 99 scripted paths including direct parser
controls and 66 missing-evidence probes. The qualification checks the M4,
16 GiB, Python 3.12 environment, MLX 0.32.4, mlx-lm 0.32.2, template flags,
registry and P0 records, rehashes the weights and records configuration hashes.
Keep the same environment and commit. Free port 8090, plug in, turn Low Power
Mode off, close unrelated apps and leave the lid open. Use loaded instead of
clean throughout if other work continues. Allow several GB of free disk.

## Launch in stages

Choose a unique batch name. Raw data and logs stay local under
results/industrial/BATCH. They can contain paths and process names.

```bash
batch=m4-v1
caffeinate -i "$py" -m experimental.industrial smoke "$batch" --condition clean
```

Review the 30 development results and server logs. Check for empty content,
format incompatibilities, repeated truncation, anomalies in token accounting,
memory pressure and startup or cleanup faults. A wrong answer alone is no
reason to change the protocol. Resolve harness faults before proceeding.
If transport failed or the study changed, start a complete smoke with a new
name. Do not select successful slots. Measurement requires a complete replayable
smoke without interruption or infrastructure failure. A timeout is a recorded
outcome and does not block measurement, but check its server log first: a
stalled server also ends as a timeout. Each response stores the model's
reasoning beside its answer. An empty answer with finish_reason "length"
means the token cap ran out during reasoning.

```bash
caffeinate -i "$py" -m experimental.industrial study "$batch" --condition clean --limit 6
```

This starts the first six measured attempts. Check operational health only.
Continue without changing settings. Repeat the command with a positive limit
to stop between slots or omit it to finish the schedule.

```bash
caffeinate -i "$py" -m experimental.industrial study "$batch" --condition clean
"$py" -m experimental.industrial report "$batch" > "results/industrial/$batch/comparison.json"
```

Study slots 0000–0503 each get a fresh server, discarded 16-token warm-up,
one active attempt and teardown. The client sends a fresh leading nonce
per request. Each trial keeps the public assistant text and tool outputs,
token usage, server RSS samples summarized by their maximum, timing, system
snapshots, grader diagnostics and request digests. A missing RSS sample
stays null. The 300-second deadline excludes startup and warm-up.
Read models → checkpoint → families → telemetry → repaired_minus_raw →
verified in the final report. The delta is a fraction. Compare all six case
deltas and missingness bounds before drawing conclusions.

An ordinary interrupt during inference records an interrupted slot. Inspect
errors before resuming under the same name. The runner validates prior
results, skips recorded slots and refuses a slot left unsealed by a hard
kill. Preserve an unresolved directory and investigate before continuing.
Do not delete slots or change statuses. Seals detect accidental changes,
not malicious modification. Keep an independent copy of the complete batch.
