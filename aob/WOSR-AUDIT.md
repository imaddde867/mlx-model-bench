# What changed when we checked the evaluator?

Post-hoc replay of the [pilot](PROTOCOL.md) at study commit
[65104cf](https://github.com/imaddde867/mlx-model-bench/commit/65104cf).
The original endpoint and files stay frozen. No new generations.
[Control outcomes](../results/wosr-audit/controls.csv) ·
[Scheduled runs](../results/wosr-audit/runs.csv) ·
[Comparison](../results/wosr-audit/comparison.csv) ·
[Reference check](../results/wosr-audit/reference.json)

**The historical evaluator can accept the wrong equipment. No observed pass depended
on that behavior.** All 48 available trajectories from 72 scheduled runs had the
same binary verdict with the original scorer and the stricter contract. Only 14
answered scenario 3, all incorrectly. This pilot cannot estimate the risk among
apparently successful structured answers because there were none.

## Primary comparison

Round 2, three sessions of the same three tasks. All rows use vendor MLX 4-bit
checkpoints, LiquidAI LFM2.5-8B-A1B (4.58 bpw) and OpenBMB MiniCPM5-2B (4.55 bpw).
See runs.csv for per-trajectory input and output token sums across turns, including
repeated context. Blank cells mean unavailable or inapplicable. These are not
unique context lengths. The repeated sessions do not create nine independent tasks.

| Model | Agent | Answers / scheduled | Official and strict passes / scheduled | Consistent finish / answers | Correct count content / observed count answers |
|---|---|---:|---:|---:|---:|
| LFM2.5 | Stirrup, no code | 9/9 | 3/9 | 3/9 | 6/6 |
| MiniCPM5 | Stirrup, no code | 3/9 | 3/9 | 3/3 | 3/3 |
| LFM2.5 | Direct | 9/9 | 0/9 | n/a | 0/6 |
| MiniCPM5 | Direct | 4/9 | 0/9 | n/a | 0/3 |

The scheduled tool-agent tie hides different failure patterns. Conditioning on
answers gives 3/9 versus 3/3, dropping all MiniCPM5 tool attempts on the hardest
task. Restricting to the three session/task pairs with both tool answers
(s1 task 1, s1 and s2 task 2) gives 1/3 versus 3/3 strict, or 3/3 each for
count content. The content diagnostic also accepts a single boxed integer.
That change alone gives 6 versus 3 successes over nine scheduled attempts,
but the additional three lack explicit finish and violate the bare-integer request.
Requiring a consistent finish eliminates the gain. None of these comparisons
supports a general model ranking.

Keep the environment-fault round 1 separate (23 answers, 13 errors). Round 2
had 25 answers, three timeouts and eight errors. The five rapid post-timeout
404s retain the existing post-hoc flag. Timing alone cannot assign model blame.
Round 3 in comparison.csv comes solely from the [redacted matched records](../paper/aaai27-b2/review-20261221/matched.json).
MiniCPM5 completed all six tool counts and all nine direct runs. All three tool
task-3 timeouts persisted. Server isolation and process cleanup changed together.
No corresponding LFM2.5 arm exists. Hashes cannot establish finish or grounding,
so no round-3 replay diagnostics are filled in.

## Three follow-ups to [issue 749](https://github.com/ibm-foundation/AssetOpsBench/issues/749)

### 1. Answer correctness and the reference

At both historical revisions, [static_json](https://github.com/ibm-foundation/AssetOpsBench/blob/7f1c092/src/evaluation/scorers/static_json.py)
calls the general parser again when flattening scalar leaves. A single standalone
number can replace an identifier, floats are printed to six decimals, and ordinary
JSON parsing collapses duplicate keys. PR 50 changes both asset and sensor.
Changing just the asset to Pump 6, just the sensor to Chiller 6 Supply Temperature,
or just the order to WO 1000045 each still passes. Chiller 7 fails.

The scorer accepted 5/5 positive and 12/22 deliberately invalid probes. These
are targeted regression cases, not a population error rate. Some probe failures
are format or type violations only. The sidecar accepts all five positives and
rejects all 22 negatives. Tasks 1 and 2 require a single integer. The separate
content diagnostic recognizes only bare and boxed integers after trimming.
Task 3 uses a flat JSON object, unique exact keys, exact types and values,
including literal timestamp strings. Key order and surrounding whitespace do
not matter. This conservative policy does not adjudicate timezone equivalence.

**The supplied end timestamp is wrong under the stated projection.** The
[question](https://github.com/ibm-foundation/AssetOpsBench/blob/7f1c092/src/couchdb/scenarios_data/scenario_3/question.txt)
excludes records lacking the measurement. Filtering the manifest data by
asset and non-null flow before taking chronological extrema gives 2,876 distinct
times from June 1 00:00:00 to June 30 23:45:00 in 2020. The final raw file row
on June 26 11:14:36 carries run status alone. There are 435 later flow values.
Substituting only the derived end in the reference causes a historical rejection.
No saved answer becomes correct with this change. The independent computation
agrees with [open PR 758](https://github.com/ibm-foundation/AssetOpsBench/pull/758)
at 95c0c3f. The anomaly flag remains the supplied value. No detector was rerun.
The prompt leaves the recipe and threshold open. Freeze these or verify the
actual dense labels before using that flag as a unique scientific target.

### 2. Completion and evidence

The [historical adapter](https://github.com/ibm-foundation/AssetOpsBench/blob/7f1c092/src/agent/stirrup_agent/trajectory.py)
can fall back to assistant text. The scorer ignores trajectory text and the
report lists tools without a dedicated termination outcome. Removing the finish
call while leaving answer 2 gives 1.000. This demonstrates a reporting gap.
The pilot device rule checks process survival and tool use. It never required
an explicit finish. The sidecar checks one final call with equal submitted,
returned and persisted answers. It flags other finish attempts for review.
This is trace evidence, not proof of an internal stop reason.

Of 23 saved Stirrup trajectories, 14 had consistent finish and nine lacked it.
All 11 passes had consistent finish. Three round-1 task-3 answers finished but
were wrong. All nine absences were LFM2.5 at 30 turns. Six were boxed correct
counts and three were unsupported task-3 answers. Direct runs have no finish
requirement. Missing trajectories have no inferred call history.

The two count prompts prescribe no particular tool. All 11 passes included
a MAIN listing matching both source orders by number, site, type, description
and failure code. Order 1000046 describes corrective action for bearing wear.
1000045 is an investigation awaiting approval. This corroborates the counts,
without proving causal use. Five passes also have explicit JSON tool errors.
Do not veto a correct answer on an unrelated failed call. The listing check
is sufficient evidence for this fixture only. It cannot certify task 3.
Invalid-call counts use the adapter's literal rejection message. Neither
counter is a complete schema validator.

### 3. IoT to TSFM without code

Task 3 explicitly requires registry lookup, projected history, file handoff
and dense detection. All six saved Stirrup trajectories are from LFM2.5 and lack
both history and TSFM calls. The round-1 IoT environment failed. In round 2 it used the
work-order code CHILLER6 instead of registry name Chiller 6 and attempted
iot__materialize_iot. The pinned TSFM docstrings cite materialize_iot but
the IoT service has no such tool. No saved evidence supports the reported
negative anomaly claim.

The three timed-out MiniCPM5 task-3 attempts in each of rounds 2 and 3 saved
no trajectory. Local console logs, which are not published, record their tool
calls with shortened outputs. All six runs resolved Chiller 6 and requested the
history of the correct sensor twice. Neither request passed a cursor, so both
returned the first 1,000 rows with has_more set. No run called a detection
recipe or recorded a final answer. The logs give the original size of each
history result as 143,499 characters. The full payload is not in the bundle.

The server logs show where the time went. In all six runs the server finished
processing a 53,304-token prompt, then hit the 900-second limit while processing
one of 53,037 tokens ([extracted log records](https://github.com/imaddde867/mlx-model-bench/blob/3c3b53b/paper/aaai27-b2/review-20261221/supplement.json),
`scenario3_prefills`). In round 3 no earlier run had used the server, so leftover
requests cannot explain those timeouts. The logs do not show whether a longer
limit would have produced a completed or correct answer.

[Harbor migration 4e15d42](https://github.com/ibm-foundation/AssetOpsBench/pull/826)
removed the historical scorer. At [bcf7bbd](https://github.com/ibm-foundation/AssetOpsBench/blob/bcf7bbd/docs/harbor-runtime.md)
verification belongs to separately supplied tasks. The sample reference still
has the disputed end. The [adapter](https://github.com/ibm-foundation/AssetOpsBench/blob/bcf7bbd/agents/stirrup_agent/README.md)
requires a nonempty answer on no-code finish and spills large outputs to files.
The obsolete materialize_iot references are gone. Spilled JSON pages alone do
not establish a usable single CSV or a completed verifier. No current Harbor
score was measured. [PR 724](https://github.com/ibm-foundation/AssetOpsBench/pull/724)
proposes a separate history-evidence check for the legacy stack.

**Next experiment.** Before spending inference time, replay a deterministic
no-code client against the actual exposed tools. Require complete cursor
traversal, 2,876 projected rows, verified extrema, a file digest and one dense
label per observation. Test missing pages and wrong sensor as negatives.
If the route fails, record a harness failure and repair it before comparison.
Then repeat both models under identical isolated lifecycles with direct,
original tool and repaired tool arms. Freeze prompts, limits and scoring,
balance order and add independent work orders with different counts and
same-digit distractors. Report paired task differences and missingness by
arm. Never pool this intervention with the historical pilot.

## Reproduction

From the repository root with Python 3.12 and pydantic 2 (tested 2.13.4),
use a trusted clone with both historical commits. Output directories must be new.

```bash
tmp=$(mktemp -d)
git clone https://github.com/ibm-foundation/AssetOpsBench.git "$tmp/aob"
for rev in 7f1c092 b63a5bc; do
  git -C "$tmp/aob" worktree add --detach "$tmp/$rev" "$rev"
  python -m aob.audit_wosr "$tmp/$rev" "$tmp/out-$rev"
  diff -ru results/wosr-audit "$tmp/out-$rev"
done
python -m unittest discover -s tests -p test_wosr.py
```

The two revisions share Git tree fe8684318d2f145c2a74aff2b6300d624ea3e0e9.
Byte-identical replay outputs verify reproduction, with no independent scorer change.
The scorer is imported from each checkout in a fresh process. To reproduce
the separate CLI check of [PR 50](https://github.com/imaddde867/mlx-model-bench/pull/50)
from the same shell, use its frozen sanitized bundle.

```bash
git fetch origin pull/50/head
git worktree add --detach "$tmp/bundle" 1ce0a51c77b536fd38a3b45f19551150bc0492ca
bundle="$tmp/bundle/results/aob-issue-749"
for rev in 7f1c092 b63a5bc; do
  PYTHONPATH="$tmp/$rev/src" python -m evaluation.cli \
    --trajectories "$bundle/trajectories" --scenarios "$tmp/$rev/src/couchdb/scenarios_data" \
    --scorer-default static_json --reports-dir "$tmp/cli-$rev"
  python - "$bundle/reports/$rev" "$tmp/cli-$rev" "$(git -C "$tmp/$rev" rev-parse HEAD)" <<'PYTHON'
import json, pathlib, sys
saved, actual = [json.loads((pathlib.Path(p) / "_aggregate.json").read_text())
                 for p in sys.argv[1:3]]
assert saved.pop("aob_revision") == sys.argv[3]
for report in (saved, actual):
    report.pop("generated_at")
assert saved == actual
PYTHON
done
```

Both CLI reports matched after checking the bundle revision tag separately and excluding generation time. The 5/11 includes
two synthetic passes. Exclude both controls from model results.
