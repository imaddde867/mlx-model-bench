# Does an order-based sensor lookup improve verified task completion?

Prospective local study, version 5, amended twice on
[2026-12-23](#amendment-2026-12-23) and twice on [2026-12-25](#third-amendment-2026-12-25),
before any measured attempt. This document contains no measured results.
Freeze the study commit and run plan before the first measured case. A commit
records the design but does not constitute external preregistration. Keep
the [historical pilot](../../aob/PROTOCOL.md), [post-hoc audit](../../aob/WOSR-AUDIT.md)
and accepted manuscript separate.

## Scope and estimand

Estimate the change in verified success from **offering** an additional
order-based inspection action, within each checkpoint on the 16 GB Apple M4.
Use all scheduled telemetry pairs, including attempts that never invoke the
shortcut. Conditioning on shortcut users would select on model behavior.

The unit is a fixed synthetic case. Six cases per family (four in the
long family) share construction rules. Three repeated executions measure within-case stability. The 18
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

In the **long** family the tool arms differ in another way. Raw pages the
history into the model's context, up to 1,000 rows at a time, with no detector.
Repaired keeps that paging tool and adds exact-name inspection through the file
handoff. Neither arm gets the order shortcut. This contrast is a separate,
secondary estimand: does offering a file route help when the series is too large
to read in context? Never pool it with the primary telemetry estimate.

This is a bounded native tool-calling agent with a deterministic synthetic detector. No
score is an official AssetOpsBench result. A separate live WOSR integration
check must verify the harvested series and dense TSFM output before claiming
that the upstream system works. Synthetic passes cannot establish that fact.

## Cases, correctness and evidence

Use 28 fixed study cases plus five separate development cases, one per
family. No pilot attempt enters a measured denominator. Avoid prompt tuning
on the study set. If a design change follows exposure to measured model
output, retain those attempts as exploratory and use new cases for confirmation.

| Family | Required answer | Evidence for a verified tool submission |
|---|---|---|
| Count | Exact integer under the stated filters | Work orders |
| Identity | Exact work order, registry name and installed sensor | Orders and asset registry |
| Telemetry | Identity plus observation count, chronological bounds and number above threshold | Orders, registry and successful inspection for that target |
| Long | Same as telemetry, over 1,344 to 2,976 fifteen-minute slots | Orders, registry, and either inspection of that target or every history page of it |
| Abstain | Specified reason when resolution is impossible | Orders and registry |

A successful shortcut lookup of the requested order counts as reading both the
orders and the registry, because it performs both lookups.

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
3. Smoke-test all 30 development attempts (five cases, two models, three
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

Run 28 cases × 2 checkpoints × 3 arms × 3 repeats = **504 attempts**.
Within each repeat rotate the arms across cases, with each arm occupying
each position once per case over three repeats. Reverse the rotation for
alternating cases within each family to balance raw versus repaired precedence. Alternate checkpoint order.
Use one fresh server per attempt and a discarded warm-up. Keep temperature
zero, the registry template settings and a common 2048 generated-token cap
per response, reasoning included. Use a fresh request ID for HTTP calls. Record actual token
counts per tokenizer. Identical decoding settings do not imply identical
token budgets in words or deterministic answers across request IDs.

Allow eight tool-agent actions including finish. Invalid actions consume
turns. Allow 300 seconds per active attempt after startup and warm-up.
At the cap this is up to 42 hours of active task budgets plus setup,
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

**Secondary outcome, fixed before measurement.** For identity, telemetry and long
cases, report whether the submitted asset and sensor are both exactly right,
whatever the other fields say. Use the same paired statistics. It measures the
lookup that the shortcut performs, needs no evidence, and never replaces the
primary estimate.

Report these secondary diagnostics alongside the primary estimate.

- Compare strict answer rates on scheduled attempts and on finished answers.
  Show how many strict tool passes lack the prescribed evidence. Report
  each status by model, family and arm. Inspect successful and failed traces
  for wrong identity, unsupported inspection and failure to abstain.
- Report the long family on its own, with the same paired statistics over its
  four cases. Reading pages in context may exceed the deadline. That is the
  mechanism under test, so a timeout counts as failure in this contrast, and
  the missingness bounds are reported beside it. State how often the repaired
  arm chose inspection, paging or both. The all-family contrast mixes two
  interventions and cannot be attributed to either.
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

## Amendment 2026-12-23

Made before any smoke or measured attempt. Cases, arms, schedule order, grading
and the primary estimate are unchanged. Three rules changed.

1. **Token cap per response: 512 to 2048, for both models.** LFM2.5 always
   reasons before answering and has no switch to turn that off. In the historical
   round-2 pilot its output exceeded or reached 512 tokens on 126 of 270 tool
   turns and 9 of 9 direct answers. MiniCPM5 never exceeded 108.
2. **Reasoning text is stored with each response.** It is a diagnostic only. It
   is never graded or returned to the model in later turns.
3. **A smoke timeout no longer blocks measurement.** It is a valid outcome under
   this protocol. Infrastructure failures and interruptions still block.

An unscored probe informed the first change. It ran LFM2.5-8B-A1B (vendor MLX
4-bit, 4.58 bpw) on the development cases through one shared server, without
request IDs or the 300-second deadline. No study case was used. Output tokens
are listed per turn. Prompt-token counts were not recorded.

| Arm | Case family | Cap | Status | Strict | Output tokens |
|---|---|---:|---|---|---|
| Direct | Identity | 512 | invalid | no | 512 |
| Direct | Telemetry | 512 | invalid | no | 512 |
| Direct | Abstain | 512 | invalid | no | 512 |
| Direct | Count | 512 | invalid | no | 512 |
| Raw | Count | 512 | limit | no | 512 on all eight turns |
| Direct | Identity | 2048 | finished | no | 936 |
| Direct | Telemetry | 2048 | finished | no | 643 |
| Direct | Abstain | 2048 | finished | no | 682 |
| Direct | Count | 2048 | finished | no | 527 |
| Raw | Count | 2048 | finished | yes | 882, 979, 1025, 591, 637 |
| Repaired | Telemetry | 2048 | limit | no | 621, 680, 1836, 1361, 1000, 1316, 2048, 2048 |

Every 512-token response was empty because the cap ran out during reasoning.
The last run took 144 seconds and still hit the cap twice, so 2048 does not
rule out truncation. The stored finish_reason identifies truncated responses.
The report does not count them. MiniCPM5 and raw telemetry were not probed.
The amended runner was then exercised once on the direct count case, with one
extra 64-token request to force truncation. Reasoning was stored both times.

## Second amendment 2026-12-23

Also made before any smoke or measured attempt. The original 28 cases (24 study,
four development) and their prompts are byte-identical to the previous version.

1. **A long family was added:** four study cases and one development case. The
   short series hold at most 13 readings, so they cannot show the historical
   failure, where one history result filled the model's context. The run plan
   grows from 432 to 504 attempts and was regenerated, so arm order for existing
   cases may differ from the previous plan. The primary estimate is unchanged.
2. **Native tool calls are stored with each response,** ungraded. The harness
   accepts JSON text actions only, so a native call remains an invalid action.

The amended runner was exercised once per model and tool arm on the long
development case. These are unscored checks with vendor MLX 4-bit checkpoints
(LFM2.5-8B-A1B 4.58 bpw, MiniCPM5-2B 4.55 bpw). Token counts are per tokenizer.

| Model | Arm | Status | Strict | Turns | Seconds | Largest prompt | Output tokens |
|---|---|---|---|---:|---:|---:|---:|
| MiniCPM5 | Raw | finished | no | 6 | 9 | 893 | 240 |
| MiniCPM5 | Repaired | finished | no | 6 | 9 | 911 | 215 |
| LFM2.5 | Raw | limit | no | 8 | 294 | 39,819 | 12,207 |
| LFM2.5 | Repaired | finished | no | 1 | 11 | 417 | 782 |

No server failed. Only LFM2.5 raw received a history page. Its next two
responses both hit the token cap. MiniCPM5 passed the maintenance code FDD1BA
instead of the registry name Pump 31 in both arms, so it never reached the
series. LFM2.5 repaired abstained without calling a tool. No attempt used
inspection successfully. If this pattern holds, both long arms will score near
zero and the contrast will say little about the file route. No prompt or case
was changed in response.

## Third amendment 2026-12-25

Made after one complete smoke batch and before any measured attempt. Cases,
answer key, arms, limits, evidence rules and the primary estimate are unchanged.
The direct prompt is byte-identical.

**The tool arms now use native tool calls instead of JSON text actions.** This
replaces the rule in the second amendment that a native call is invalid.

- One call runs per message. If a message holds several, only the first runs.
- A message without a usable call returns an error and consumes one action.
- finish takes the answer as a JSON value encoded as a string. An unencoded value
  is also accepted. Types inside the answer are still checked exactly.
- The plan digest now covers every prompt and tool definition.

**Why.** Smoke batch m4-v3 at commit 874cb57 completed all 30 development
attempts with no infrastructure failure, and none was correct: 19 finished with
a wrong answer, 8 reached the action limit, 2 timed out and 1 was invalid. In
the count case both models submitted 0 in both tool arms without reading any
record. LFM2.5 once issued a native inspect call for the correct asset, which
the harness rejected. The batch is retained locally.

**Unscored checks behind the change.** All used development cases and vendor MLX
4-bit checkpoints (LFM2.5-8B-A1B 4.58 bpw, MiniCPM5-2B 4.55 bpw).

- A probe with raw-arm tools, a shorter prompt and one attempt per case. LFM2.5
  was correct on count and identity and wrong on abstain. Its telemetry case was
  not run. MiniCPM5 was wrong on count, identity, abstain and telemetry, but read
  the records each time. The prompt also differed, so the format alone cannot be
  credited.
- The amended runner, one attempt each. LFM2.5 raw count was verified.
  MiniCPM5 repaired telemetry used the order shortcut and returned correct
  values, but gave the observation count as a string and failed the type rule.
  The rule was not relaxed.

This change followed smoke accuracy, which step 3 of the go/no-go rules warns
against. It is justified as a harness defect, since valid tool calls were
rejected, but it was informed by development results. No study case was run.

## Fourth and final amendment 2026-12-25

Made after smoke batch m4-v4 and before any measured attempt. Cases, answer key,
arms, limits, the primary estimate and the direct prompt are unchanged.

1. **finish has typed fields** in both tool arms, replacing one encoded string.
   Counts are declared as integers. Blank fields count as omitted. Every route
   case offers abstain, so the tool list does not reveal the answer.
2. **Arguments are converted to their declared type** when the text is a plain
   integer, or an integer was given for a text field. The server already does this
   for MiniCPM5 but not for LFM2.5, so the harness now does it for both. In the
   tool arms this relaxes the earlier rule that rejected numeric strings. The
   direct arm keeps that rule, which is another reason not to compare it closely.
3. **A successful shortcut lookup counts as order and registry evidence.** Before,
   a correct answer reached through the shortcut alone would have been unverified.
   This can only raise the repaired arm's verified score. Report how many repaired
   passes depend on it.
4. **Correct asset and sensor is a secondary outcome,** defined above.

**Smoke batch m4-v4** at commit a5721e8 completed 30 attempts with no
infrastructure failure: 24 finished, 2 invalid, 2 at the action limit, 2 timed
out. Three of 20 tool attempts were verified, all LFM2.5 (count in both arms,
identity repaired). Direct had none of 10. In repaired telemetry, MiniCPM5 gave
correct values with the count as a string, and LFM2.5 used the shortcut without
reading orders or assets. These two traces prompted changes 1 to 3. The batch was
declared clean, but a macOS updater used about 100% CPU through much of its
second half.

Before committing, the amended runner was tried once per model on repaired
telemetry, unscored. Both were verified. LFM2.5 used only the shortcut, so its
pass depends on change 3.

**Freeze.** The development cases have now informed four rounds of changes, so
smoke scores say nothing about held-out performance. After smoke batch m4-v5,
change the design only for a harness defect, never for a low score. A null or
near-zero result is reportable.
