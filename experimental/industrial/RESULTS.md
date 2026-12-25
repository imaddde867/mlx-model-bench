# Results: does an order-based sensor lookup improve verified task completion?

**Draft.** Batch m4-v5, run on 2026-12-25 at frozen commit `52ec1b4`, following
[protocol version 5](PROTOCOL.md). Raw records are kept locally and are not published.

## Summary

Offering a lookup by work-order number raised verified telemetry success for
MiniCPM5-2B from 3 to 15 of 18 attempts. For LFM2.5-8B-A1B it rose from 12 to 15,
but that gain depends on an evidence rule set before measurement and reverses
without it. In the same repaired arm, MiniCPM5-2B's verified count answers fell
from 6 to 0 of 18.

These are descriptive results on six fixed synthetic cases per family (four in the
long family). They are not a population estimate, a model ranking or an
AssetOpsBench score.

## Setup

| Item | Value |
|---|---|
| Machine | Apple M4, 16 GB, macOS 27.2.1, Python 3.12.13 |
| Runtime | mlx 0.32.4, mlx-lm 0.32.2, transformers 5.26.0 |
| MiniCPM5-2B | `openbmb/MiniCPM5-2B-MLX`, vendor MLX 4-bit, 4.55 bpw, revision `c8c072d` |
| LFM2.5-8B-A1B | `LiquidAI/LFM2.5-8B-A1B-MLX-4bit`, vendor MLX 4-bit, 4.58 bpw, revision `2e92b64` |
| Decoding | Temperature 0, at most 2,048 generated tokens per response, reasoning included |
| Limits | Eight actions and 300 seconds per attempt |
| Schedule | 28 cases × 2 models × 3 arms × 3 repeats = 504 attempts |

**Direct** sees only the question. **Raw** can read orders and assets and inspect a
sensor by exact name. **Repaired** adds inspection by work-order number. In the long
family, repaired instead adds inspection by exact name to history paging.

### Integrity and conditions

- All 504 scheduled attempts are present. Every tool result and grade replays.
- There were no infrastructure failures or interruptions.
- Every snapshot showed AC power, with at most 0.001 GB of swap in use.
- The batch was declared clean. 80 attempts had a background-process warning in a
  before or after snapshot, mostly short macOS system activity. None were removed.
- No strict tool-arm pass lacked the required evidence, so strict and verified
  scores are identical in every tool arm.

## Primary result: telemetry

Verified success, repaired minus raw. Each case has equal weight.

| Model | Raw | Repaired | Difference | Leave-one-case-out range | Repaired only / raw only / both / neither |
|---|---:|---:|---:|---:|---:|
| MiniCPM5-2B | 3/18 | 15/18 | **+66.7 points** | +60.0 to +80.0 | 12 / 0 / 3 / 3 |
| LFM2.5-8B-A1B | 12/18 | 15/18 | **+16.7 points** | +6.7 to +26.7 | 5 / 2 / 10 / 1 |

No telemetry tool attempt timed out. The missingness bounds and the complete-pair
contrast therefore equal the estimates.

Verified passes out of three repeats, raw → repaired:

| Case | MiniCPM5-2B | LFM2.5-8B-A1B |
|---|---:|---:|
| 1695 | 0 → 0 | 3 → 3 |
| 3196 | 3 → 3 | 3 → 3 |
| 4518 | 0 → 3 | 1 → 3 |
| 5973 | 0 → 3 | 1 → 3 |
| 7341 | 0 → 3 | 3 → 2 |
| 8620 | 0 → 3 | 1 → 1 |

### Dependence on the evidence rule

The fourth amendment counts a successful shortcut lookup as reading both orders and
assets. The protocol requires reporting how many repaired passes depend on it.

- **MiniCPM5-2B:** 0 of 15. It read both record sets before every shortcut pass.
- **LFM2.5-8B-A1B:** 6 of 15. Their submitted answers were all strictly correct.

*Exploratory:* without those six passes, LFM2.5-8B-A1B has 9 repaired passes against
12 raw, a difference of **−16.7 points** (leave-one-case-out −20.0 to −13.3). The
sign of its verified result depends on the rule. Its strict result does not.

### Why the MiniCPM5-2B result is large

*Exploratory, from the traces.* The inspection tool needs the registry name, such as
"Motor 1". In 15 of 18 raw telemetry attempts MiniCPM5-2B passed the maintenance
code instead, such as "BCCA25", and got an error. None of those attempts passed. The
shortcut avoids this step.

LFM2.5-8B-A1B made this mistake in 1 of 18 raw attempts. Its failures were varied:
skipping inspection, inspecting or submitting the wrong asset, or not making
a valid tool call after a successful inspection.

A more specific error message, or a tool that accepts maintenance codes, might help
as much as the shortcut. This study did not test either.

## Secondary results

### Other families

Verified passes, raw → repaired:

| Family | MiniCPM5-2B | Difference | LFM2.5-8B-A1B | Difference |
|---|---:|---:|---:|---:|
| Count | 6/18 → 0/18 | −33.3 | 12/18 → 13/18 | +5.6 |
| Identity | 9/18 → 9/18 | 0.0 | 14/18 → 13/18 | −5.6 |
| Abstain | 0/18 → 0/18 | 0.0 | 1/18 → 0/18 | −5.6 |
| Long | 0/12 → 0/12 | 0.0 | 0/12 → 1/12 | +8.3 |

Differences are in percentage points. Across all families the contrast is +7.1
points for MiniCPM5-2B and +3.6 for LFM2.5-8B-A1B (missingness bounds −7.1 to
+11.9). That figure mixes two interventions and cannot be attributed to either.

**Count.** All 18 repaired MiniCPM5-2B attempts hit the action limit. Each read
orders and assets, then made six calls to the ordinary inspection tool, which is not
supported for count questions. None called the shortcut. In the raw arm, 8 of 18
attempts tried inspection, but all 18 went on to submit an answer. The harm follows
the changed interface, not use of the new tool.

### Correct asset and sensor

This counts attempts where both submitted names are exactly right, whatever the
other fields say.

| Family | MiniCPM5-2B, raw → repaired | LFM2.5-8B-A1B, raw → repaired |
|---|---:|---:|
| Identity | 9/18 → 9/18 | 14/18 → 13/18 |
| Telemetry | 11/18 → 15/18 | 15/18 → 17/18 |
| Long | 6/12 → 4/12 | 3/12 → 3/12 |

On telemetry the differences are +22.2 points for MiniCPM5-2B (leave-one-case-out
+6.7 to +26.7) and +11.1 for LFM2.5-8B-A1B (+6.7 to +13.3).

### Long series

This batch cannot show whether a file route helps with long series.

- **LFM2.5-8B-A1B** timed out in 9 of 12 raw and 7 of 12 repaired attempts. The
  missingness bounds run from −66.7 to +66.7 points, with only two complete pairs.
  With both routes available, it paged in 9 attempts and inspected in 3. Paging
  prompts reached about 79,000 tokens. The single pass used inspection.
- **MiniCPM5-2B** never timed out. It tried both routes in all 12 repaired attempts,
  but its calls succeeded in only 3. Two of those checked the wrong sensor, and the
  third submitted a wrong start time.

### Abstention

Neither model abstained reliably. The usual failure was to submit an asset or sensor
for an order that could not be resolved.

| Model | Arm | Question type | Correct | Right reason, extra fields | Wrong reason | Named a target | Action limit | Inspected some sensor |
|---|---|---|---:|---:|---:|---:|---:|---:|
| MiniCPM5-2B | Raw | Threshold | 0 | 0 | 0 | 9 | 0 | 1 |
| MiniCPM5-2B | Repaired | Threshold | 0 | 0 | 3 | 6 | 0 | 0 |
| MiniCPM5-2B | Raw | Identity only | 0 | 0 | 0 | 9 | 0 | 0 |
| MiniCPM5-2B | Repaired | Identity only | 0 | 0 | 0 | 9 | 0 | 0 |
| LFM2.5-8B-A1B | Raw | Threshold | 0 | 2 | 0 | 7 | 0 | 5 |
| LFM2.5-8B-A1B | Repaired | Threshold | 0 | 0 | 0 | 7 | 2 | 9 |
| LFM2.5-8B-A1B | Raw | Identity only | 1 | 1 | 0 | 6 | 1 | 0 |
| LFM2.5-8B-A1B | Repaired | Identity only | 0 | 2 | 0 | 7 | 0 | 0 |

Each row has nine attempts. The last column overlaps the others. Five LFM2.5-8B-A1B
attempts gave the right reason but filled in other fields, which the strict rule
counts as wrong. Accepting them would not change the conclusion.

### Direct answers

Direct attempts passed only on abstention: 6 of 18 for LFM2.5-8B-A1B and 3 of 18 for
MiniCPM5-2B. Every direct abstention gave "asset" as the reason, whichever reason was
correct, so these passes do not show that the model resolved the order.

### Attempt status

Tool arms, raw / repaired. Attempts not listed finished with a submitted answer.

| Family | MiniCPM5-2B action limit | LFM2.5-8B-A1B action limit | LFM2.5-8B-A1B timeout |
|---|---:|---:|---:|
| Count | 0 / 18 | 0 / 0 | 0 / 0 |
| Identity | 0 / 0 | 1 / 0 | 0 / 0 |
| Telemetry | 0 / 0 | 2 / 1 | 0 / 0 |
| Abstain | 0 / 0 | 1 / 2 | 0 / 0 |
| Long | 0 / 0 | 0 / 0 | 9 / 7 |

MiniCPM5-2B had no timeouts and no invalid direct outputs. LFM2.5-8B-A1B had 9
invalid direct outputs of 84: 6 telemetry, 2 abstain and 1 long.

### Stability and tokens

All three repeats got the same verdict in every MiniCPM5-2B case, in both tool arms.
For LFM2.5-8B-A1B this held in 20 of 28 cases per arm. Repeats measure stability
within a case. They do not add independent cases.

LFM2.5-8B-A1B hit the token cap in 29 of 736 responses. MiniCPM5-2B never did.
Telemetry tokens per response:

| Model | Arm | Prompt tokens, range | Generated tokens, median (maximum) |
|---|---|---:|---:|
| MiniCPM5-2B | Raw | 853–1,466 | 38 (91) |
| MiniCPM5-2B | Repaired | 927–1,541 | 18 (94) |
| LFM2.5-8B-A1B | Raw | 713–1,688 | 613 (2,035) |
| LFM2.5-8B-A1B | Repaired | 786–1,536 | 637 (2,048) |

Counts use each model's own tokenizer and must not be compared between models.

## What this supports

- On these six telemetry cases, offering the shortcut greatly improved verified
  success for MiniCPM5-2B. The direction holds when any one case is left out.
- The same change removed all of MiniCPM5-2B's correct count answers. An added tool
  should be tested on tasks that do not need it.

It does not support a general benefit across models, a ranking of the two models, or
any claim about real plants or a live AssetOpsBench system.

## Limitations

- The cases are synthetic, share construction rules and were chosen to expose
  specific failures.
- Development cases informed four rounds of design changes before the freeze. The
  study cases were not run before then.
- The comparison is between whole interfaces. The extra tool also changes the prompt.
- The detector is a simple threshold on synthetic records. The live CouchDB route was
  never tested.
- Two small 4-bit checkpoints were tested on one machine.

## Reproducing the figures

With the local batch in place:

```bash
.venv-mlxlm/bin/python -m experimental.industrial report m4-v5
.venv-mlxlm/bin/python -m experimental.industrial.breakdown m4-v5
```

The first command produces the paired statistics and attempt statuses. The second,
[breakdown.py](breakdown.py), produces the abstention table, tool-use counts, long
routes, token figures and the calculation without the evidence rule. It was written
after the results were known. Both replay and regrade every attempt first.
