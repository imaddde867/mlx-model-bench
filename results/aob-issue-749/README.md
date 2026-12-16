# Evidence for AssetOpsBench issue #749 follow-ups

Sanitized traces and negative controls for the three follow-up issues requested on
[ibm-opensource/AssetOpsBench#749](https://github.com/ibm-opensource/AssetOpsBench/issues/749):
scorer correctness, termination reporting, and the `--no-code` IoT-to-TSFM tool path.

This is a reproducer, not evidence that any fix exists.

## Revisions

| What | Revision |
|---|---|
| AOB the runs were made on | `7f1c092f533c23bab6dc60cfefc2681ae70534cd` (pinned, see `aob/PROTOCOL.md`) |
| AOB re-scored on 2026-12-16 | `7f1c092` and `b63a5bc2bd426aedfb0b5e2fd8da6dd0327b2108` (main; the two commits after `7f1c092` only touch `SECURITY.md`) |
| Source runs | `results/aob-pilot-r2/` (round 2, LFM2.5-8B-A1B `mlx-4bit`, `stirrup-agent --no-code`, temperature 0, `max_turns` 30) |

## Contents

- `trajectories/real/`: the nine LFM2.5 round-2 tool-agent trajectories (3 sessions x
  scenarios 1-3), copied from `results/aob-pilot-r2/lfm2.5-8b-a1b/s*/trajectories/`.
  Only changes: absolute home paths replaced with `<local>/`, and `run_id` prefixed
  with model and session so all nine score in one pass.
- `trajectories/controls/`: two synthetic negative controls built by `aob/issue749.py`.
- `reports/<aob sha>/`: AOB's own `evaluate --scorer-default static_json` output on
  the bundle at each revision, plus a one-table `summary.md`.

## What the traces show (all from `trajectories/real/`)

| Scenario | Sessions | finish called | Turns | Answer | static_json |
|---|---|---|---|---|---|
| 1 | 3/3 | yes, final turn only (index 29 of 30) | 30 | `2` | pass |
| 2 | 3/3 | no | 30 | `\boxed{1}` (last assistant text) | fail, model value `{1}` |
| 3 | 3/3 | no | 30 | JSON from last assistant text | fail, score 0.308 |

Scenario 3 tool calls, identical in all three sessions: `wo__list_workorders`,
`iot__asset_detail` (`CHILLER6`, unknown asset), `iot__asset_ids`, `iot__materialize_iot`
(not a valid tool). No tsfm call.

## Negative controls

| Control | Built from | Change | Correct behaviour | Observed at 7f1c092 and b63a5bc |
|---|---|---|---|---|
| `control_wrong_asset_same_number_3` | scenario 3 gold | `asset` = `Pump 6` and `sensor` = `Chiller 6 Supply Temperature`; both normalize to `6`, like the gold values | fail | pass, score 1.000 |
| `control_no_finish_1` | `lfm2.5-8b-a1b_s1_stirrup_no_code_1` | finish call removed, answer `2` kept | an explicit termination state, and a pass that does not ignore it | pass, score 1.000, same as the original run. `finish` is missing only indirectly, from `ops.unique_tools` and `ops.tool_call_count` (1 vs 2); there is no stop-reason field |

## Reproduce

```bash
git clone https://github.com/ibm-opensource/AssetOpsBench ~/aob && git -C ~/aob checkout 7f1c092
(cd ~/aob && uv sync)
python3 aob/issue749.py build --aob ~/aob   # rewrites trajectories/ from results/aob-pilot-r2
python3 aob/issue749.py score --aob ~/aob   # writes reports/7f1c092/
```

Scoring needs no CouchDB, model server or credentials.

## Not in this bundle

- The `iot.history` payload size (143,499 characters, next prompt ~53k tokens) comes
  from the local mlx_lm server logs, which are git-ignored (`results/aob-pilot*/logs/`).
  The MiniCPM5 scenario 3 runs timed out and wrote no trajectory.
