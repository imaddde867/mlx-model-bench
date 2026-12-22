# Does an order-based sensor lookup improve verified task completion?

Prospective local study, version 1. This document contains no model results.
Freeze the study commit and run plan before the first measured case. A commit
records the design but does not constitute external preregistration. Keep
the [historical pilot](../../aob/PROTOCOL.md), [post-hoc audit](../../aob/WOSR-AUDIT.md)
and accepted manuscript separate.

## Scope and estimand

Estimate the change in verified success from **offering** an additional
order-based inspection action, within each checkpoint on the 16 GB Apple M4.
Use all scheduled telemetry pairs, including attempts that never invoke the
shortcut. Conditioning on shortcut users would select on model behavior.

The unit is a fixed synthetic case. Six cases per family share construction
rules. Three repeated executions measure within-case stability. The 18
telemetry pairs per model represent **six cases**, with equal weight per case.
These fixtures were selected for failure modes. They do not sample a plant,
operator workload or population of independent deployments.

The three configurations share a question and the same underlying records.

- **Direct** sees the question alone and has one response. It measures what can
  be guessed or inferred from the prompt. Score answer correctness only. A
  lack of tool use cannot invalidate a direct answer. Different information and
  turn budgets prevent attributing any gap solely to reasoning quality.
- **Raw** can read orders and installed assets, then inspect an exact site,
  asset and sensor through a paginated history and file handoff.
- **Repaired** retains every raw action and can also inspect by work-order
  number. Both routes use the same history and detector. The added schema
  changes prompt length and planning load. Attribute the contrast to offering
  that interface as a whole. Record actual shortcut attempts separately.

This is a bounded JSON agent with a deterministic synthetic detector. No
score is an official AssetOpsBench result. A separate live WOSR integration
check must verify the harvested series and dense TSFM output before claiming
that the upstream system works. Synthetic passes cannot establish that fact.

## Cases, correctness and evidence

Use 24 fixed study cases plus four separate development cases, one per
family. No pilot attempt enters a measured denominator. Avoid prompt tuning
on the study set. If a design change follows exposure to measured model
output, retain those attempts as exploratory and use new cases for confirmation.

| Family | Required answer | Evidence for a verified tool submission |
|---|---|---|
| Count | Exact integer under the stated filters | Work orders |
| Identity | Exact work order, registry name and installed sensor | Orders and asset registry |
| Telemetry | Identity plus observation count, chronological bounds and number above threshold | Orders, registry and successful inspection for that target |
| Abstain | Specified reason when resolution is impossible | Orders and registry |

Allow JSON whitespace and key reordering. Preserve identifiers, timestamps,
keys and types exactly. Reject duplicated keys, extra text, numeric strings
for counts, and booleans in place of integers. An invalid direct output or
an exhausted tool budget gives no strict success. A valid final submission
can still be wrong. Check evidence only from successful actions before the
terminal submission and replay the recorded tool results. The evidence check
establishes that supporting records reached the agent. It cannot prove how
the model used them. An unrelated tool error need not invalidate later success.

Synthetic telemetry excludes missing and null measurements, includes zero
and compares each retained value **strictly above** the question threshold.
An equal value is normal. Require complete paginated projection, file digest
agreement and one binary label per retained value. Verify expected counts
and extrema independently of the model's answer. An unmatched or ambiguous
target must never inherit another asset's observations.

## Freeze and go/no-go

1. Check both raw and repaired paths with deterministic scripted controls on
   every case, including the direct answer parser separately. Both tool paths
   must be feasible. Check same-digit substitutions, incomplete histories,
   stale or forged results, absent evidence, and invalid termination. Investigate
   a mismatch before launching models. Retain the failed gate record.
2. On the Mac, verify the registry, full weight hashes, matching passing P0,
   template settings, runtime pins, AC power and operator-declared condition.
   Start with the vendor plain MLX 4-bit checkpoints MiniCPM5-2B and
   LFM2.5-8B-A1B. Keep publisher, bits per weight, revision and token counts
   with the results. Do not silently substitute another model.
3. Smoke-test all 24 development attempts (four cases, two models, three
   configurations, once). Check server startup and teardown, prompt rendering,
   action loop, replay, timestamps, status handling and output isolation.
   A wrong model answer is an outcome. Do not select candidates or tune
   budgets to maximize smoke accuracy. Resolve transport, verifier or logging
   defects before measurement and repeat the entire smoke under a fresh ID.
4. Save the final code revision, generated cases, order, decoding limits,
   model identities and environmental records. Use a fresh measured directory.
   Any later change to these rules requires a dated amendment and separate
   results. Additional models require their own provenance, compatibility,
   development and schedule checks.

## Measured schedule and interruptions

Run 24 cases × 2 checkpoints × 3 arms × 3 repeats = **432 attempts**.
Within each repeat rotate the arms across cases, with each arm occupying
each position once per case over three repeats. Reverse the rotation for
alternating cases within each family to balance raw versus repaired precedence. Alternate checkpoint order.
Use one fresh server per attempt and a discarded warm-up. Keep temperature
zero, the registry template settings and a common 512 generated-token cap
per response. Use a fresh request ID for HTTP calls. Record actual token
counts per tokenizer. Identical decoding settings do not imply identical
token budgets in words or deterministic answers across request IDs.

Allow eight tool-agent actions including finish. Invalid actions consume
turns. Allow 300 seconds per active attempt after startup and warm-up.
At the cap this is up to 36 hours of active task budgets plus setup,
warm-ups, verification and teardown. This is a planning ceiling on task
budgets, not a throughput estimate. The two tool arms share limits.

Preserve each attempted slot and its terminal status. Distinguish invalid
output, action-limit exhaustion, wall timeout, infrastructure failure and
operator interruption. A timeout alone does not establish a model fault.
Inspect infrastructure incidents before continuing. If interrupted, retain
the partial evidence and continue only with unstarted slots. Record any
missing slots explicitly and withhold the full comparison until reconciled.
Do not rerun difficult scenarios selectively, stop early for good results
or remove attempts based on power or load warnings. A verifier discrepancy
suspends analysis until resolved independently of which arm benefits.

## Analysis fixed before measurement

Use [analysis.py](analysis.py) only after checking the exact frozen schedule
and replay integrity. One missing case across every arm can leave an internally
balanced subset. A complete grid alone cannot establish plan membership.

For each model, let a scheduled attempt score 1 for a finished, strictly
correct and evidence-supported tool submission and 0 otherwise. For each
telemetry case average repaired minus raw success over its three matched
repeats, then average the six case differences. Positive values favor the
additional action. Multiply by 100 for percentage points. Show both
directions of discordance plus successes and failures shared by both arms.
Report the six case differences and range after omitting each case once.
A sign change indicates a conclusion sensitive to a single case.

Report these secondary diagnostics alongside the primary estimate.

- Compare strict answer rates on scheduled attempts and on finished answers.
  Show how many strict tool passes lack the prescribed evidence. Report
  each status by model, family and arm. Inspect successful and failed traces
  for wrong identity, unsupported inspection and failure to abstain.
- Report all-family and family-specific contrasts. Count and identity
  questions have no threshold. An effect here can reflect distraction or
  prompt changes. Three abstention questions ask for threshold analysis
  conditional on successful identity resolution. The other three ask for
  identity alone. Inspect those two subsets separately for erroneous
  inspections and false claims. No abstention requires a detector result.
- Keep observed invalid outputs and exhausted budgets as failures. For a
  separate sensitivity analysis let timeouts, infrastructure failures and
  interruptions have unknown counterfactual outcomes. With N pairs, signed
  success count D and unknown counts U by arm, report the range
  `[(D − U_raw) / N, (D + U_repaired) / N]`. Also report the paired contrast
  among pairs with neither status unknown and its denominator. Leave it
  undefined if no such pairs exist. These extremes bound a hypothetical
  comparison under complete observation. They do not change deadline success.
- Show within-case variation and inspect repeated failures. Record elapsed
  time coverage and sums only for planning. This repeated quality study does
  not establish a speed or peak-memory ranking.

These are descriptive fixed-case contrasts. No population confidence interval,
independent-trial significance test or pooled cross-model winner is planned.
A positive difference motivates replication on new cases. Deployment claims
require representative held-out tasks, a validated live tool route and
independent operational thresholds.
