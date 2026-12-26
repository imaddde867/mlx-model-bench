# Results: does an order-based sensor lookup improve verified task completion?

**Draft.** Batch m4-v5, run on 2026-12-25 at frozen commit `52ec1b4`, following
[protocol version 5](PROTOCOL.md). Raw records are kept locally. A redacted record of every
attempt is in [evidence/](evidence/README.md).

## Summary

Offering a lookup by work-order number raised verified telemetry success for
MiniCPM5-2B from 3 to 15 of 18 attempts. For LFM2.5-8B-A1B it rose from 12 to 15,
but that gain depends on an evidence rule and reverses without it. The rule was added
before measurement, after a smoke test showed LFM2.5-8B-A1B using the shortcut alone. In the same repaired arm, MiniCPM5-2B's verified count answers fell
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

- All 504 scheduled attempts are present. The report command replays every tool result
  and grade for the 488 attempts that did not time out. It checks less for the 16
  timeouts, so their 93 tool results were replayed separately, with no mismatches.
- A second grader, written from the protocol by a separate Claude agent that saw neither
  the first grader, the answer key nor any grade, agrees on all 504 attempts
  ([reference_grader.py](reference_grader.py)). It checks how the rules were applied, not
  whether they are the right rules.
- There were no infrastructure failures or interruptions.
- Every snapshot showed AC power, with at most 0.001 GB of swap in use.
- The batch was declared clean. 80 attempts had a background-process warning in a
  before or after snapshot, all from macOS processes. Snapshots do not show load
  during an attempt. No attempts were removed.
- No strict tool-arm pass lacked the required evidence, so strict and verified
  scores are identical in every tool arm.
- Token counts for every family and arm are in [Stability and tokens](#stability-and-tokens).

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

### Shortcut use

The estimate covers offering the shortcut, whether or not the model used it.

- **MiniCPM5-2B** used it in 15 of 18 repaired attempts, and all 15 passed. The three
  failures, all on case 1695, never used it. They made the naming error described below, then
  inspected the neighboring asset, Fan 4, and submitted its data for the order.
- **LFM2.5-8B-A1B** used it in 11 of 18 attempts, and 8 passed. Its other 7 passes
  used ordinary inspection.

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

In 14 of its 15 failed raw attempts, MiniCPM5-2B then submitted zero observations and
zero anomalies. It reported no anomalies for a sensor it had never managed to read.
LFM2.5-8B-A1B did this in 2 raw attempts, without trying to inspect anything.

No repaired telemetry attempt reported zero observations, but unsupported reports did
not disappear. Two repaired LFM2.5-8B-A1B attempts submitted zero anomalies after the
tool had returned 1 (case 7341) and 3 (case 8620). MiniCPM5-2B also submitted zero
observations and zero anomalies outside this family: 12 of 12 raw and 9 of 12 repaired
long attempts, and 8 of 9 raw and 6 of 9 repaired threshold questions that called for
abstention. LFM2.5-8B-A1B did so in 3 raw and 1 repaired long attempts and in 3 raw
abstention attempts.

LFM2.5-8B-A1B used a maintenance code in 1 of 18 raw attempts. Its failures varied:
skipping inspection, inspecting or submitting the wrong asset, or not making
a valid tool call after a successful inspection.

A more specific error message, or a tool that accepts maintenance codes, might help
as much as the shortcut. This study did not test either.

## Secondary results

### Other families

Verified success, raw → repaired. Differences are in percentage points.

| Family | Model | Passes | Difference | Leave-one-case-out range | Repaired only / raw only / both / neither |
|---|---|---:|---:|---:|---:|
| Count | MiniCPM5-2B | 6/18 → 0/18 | −33.3 | −40.0 to −20.0 | 0 / 6 / 0 / 12 |
| Count | LFM2.5-8B-A1B | 12/18 → 13/18 | +5.6 | −6.7 to +13.3 | 4 / 3 / 9 / 2 |
| Identity | MiniCPM5-2B | 9/18 → 9/18 | 0.0 | 0.0 to 0.0 | 0 / 0 / 9 / 9 |
| Identity | LFM2.5-8B-A1B | 14/18 → 13/18 | −5.6 | −6.7 to 0.0 | 1 / 2 / 12 / 3 |
| Abstain | MiniCPM5-2B | 0/18 → 0/18 | 0.0 | 0.0 to 0.0 | 0 / 0 / 0 / 18 |
| Abstain | LFM2.5-8B-A1B | 1/18 → 0/18 | −5.6 | −6.7 to 0.0 | 0 / 1 / 0 / 17 |
| Long | MiniCPM5-2B | 0/12 → 0/12 | 0.0 | 0.0 to 0.0 | 0 / 0 / 0 / 12 |
| Long | LFM2.5-8B-A1B | 0/12 → 1/12 | +8.3 | 0.0 to +11.1 | 1 / 0 / 0 / 11 |

LFM2.5-8B-A1B's count difference changes sign when one case is left out, so it depends
on a single case. Its identity, abstain and long differences each rest on a net change
of one attempt.

Missingness bounds equal the estimate everywhere except LFM2.5-8B-A1B's long family,
covered below. Across all families the contrast is +7.1 points for MiniCPM5-2B and +3.6
for LFM2.5-8B-A1B (missingness bounds −7.1 to +11.9; +2.7 over its 74 complete pairs). That figure mixes two
interventions and cannot be attributed to either.

**Count.** All 18 repaired MiniCPM5-2B attempts hit the action limit. Each read
orders and assets, then made six calls to the ordinary inspection tool, which is not
supported for count questions. None called the shortcut. In the raw arm, 8 of 18
attempts tried inspection, but all 18 went on to submit an answer. The harm follows
the changed interface, not use of the new tool. These are missing answers under an
eight-action limit, not wrong counts. A larger limit was not tested. The tool offers
inspection on count questions although it can never succeed there, and its error,
"unsupported action", does not say why.

### Correct asset and sensor

This counts attempts where both submitted names are exactly right, whatever the
other fields say.

| Family | Model | Correct | Difference | Leave-one-case-out range | Repaired only / raw only / both / neither |
|---|---|---:|---:|---:|---:|
| Identity | MiniCPM5-2B | 9/18 → 9/18 | 0.0 | 0.0 to 0.0 | 0 / 0 / 9 / 9 |
| Identity | LFM2.5-8B-A1B | 14/18 → 13/18 | −5.6 | −6.7 to 0.0 | 1 / 2 / 12 / 3 |
| Telemetry | MiniCPM5-2B | 11/18 → 15/18 | +22.2 | +6.7 to +26.7 | 4 / 0 / 11 / 3 |
| Telemetry | LFM2.5-8B-A1B | 15/18 → 17/18 | +11.1 | +6.7 to +13.3 | 3 / 1 / 14 / 0 |
| Long | MiniCPM5-2B | 6/12 → 4/12 | −16.7 | −33.3 to +11.1 | 1 / 3 / 3 / 5 |
| Long | LFM2.5-8B-A1B | 3/12 → 3/12 | 0.0 | −22.2 to +22.2 | 3 / 3 / 0 / 6 |

Both long-family ranges change sign when one case is left out. LFM2.5-8B-A1B's
missingness bounds there are −75.0 to +58.3 points, and both of its complete pairs favor
raw (−100.0 points).

### Differences by case

Repaired minus raw in percentage points, averaged over three repeats. Verified telemetry
is in the primary result.

| Family | Case | Verified, MiniCPM5-2B | Verified, LFM2.5-8B-A1B | Correct target, MiniCPM5-2B | Correct target, LFM2.5-8B-A1B |
|---|---:|---:|---:|---:|---:|
| Count | 1774 | 0.0 | +66.7 | n/a | n/a |
| Count | 3529 | −100.0 | +33.3 | n/a | n/a |
| Count | 5180 | 0.0 | −33.3 | n/a | n/a |
| Count | 6821 | −100.0 | 0.0 | n/a | n/a |
| Count | 7304 | 0.0 | −33.3 | n/a | n/a |
| Count | 9216 | 0.0 | 0.0 | n/a | n/a |
| Identity | 2005 | 0.0 | 0.0 | 0.0 | 0.0 |
| Identity | 4701 | 0.0 | 0.0 | 0.0 | 0.0 |
| Identity | 6132 | 0.0 | 0.0 | 0.0 | 0.0 |
| Identity | 7810 | 0.0 | −33.3 | 0.0 | −33.3 |
| Identity | 8397 | 0.0 | 0.0 | 0.0 | 0.0 |
| Identity | 9485 | 0.0 | 0.0 | 0.0 | 0.0 |
| Abstain | 1298 | 0.0 | 0.0 | n/a | n/a |
| Abstain | 2914 | 0.0 | 0.0 | n/a | n/a |
| Abstain | 4802 | 0.0 | 0.0 | n/a | n/a |
| Abstain | 6912 | 0.0 | −33.3 | n/a | n/a |
| Abstain | 7065 | 0.0 | 0.0 | n/a | n/a |
| Abstain | 8507 | 0.0 | 0.0 | n/a | n/a |
| Long | 3057 | 0.0 | 0.0 | −100.0 | +66.7 |
| Long | 3194 | 0.0 | +33.3 | 0.0 | 0.0 |
| Long | 3468 | 0.0 | 0.0 | 0.0 | 0.0 |
| Long | 3879 | 0.0 | 0.0 | +33.3 | −66.7 |
| Telemetry | 1695 | see above | see above | 0.0 | 0.0 |
| Telemetry | 3196 | see above | see above | 0.0 | 0.0 |
| Telemetry | 4518 | see above | see above | 0.0 | +33.3 |
| Telemetry | 5973 | see above | see above | +100.0 | +33.3 |
| Telemetry | 7341 | see above | see above | 0.0 | 0.0 |
| Telemetry | 8620 | see above | see above | +33.3 | 0.0 |

### Strict passes among finished answers

Every scheduled attempt counts in the tables above. This one drops attempts that never
submitted a valid answer, so its denominators differ between arms.

| Family | Model | Direct | Raw | Repaired |
|---|---|---:|---:|---:|
| Telemetry | MiniCPM5-2B | 0/18 | 3/18 | 15/18 |
| Telemetry | LFM2.5-8B-A1B | 0/12 | 12/16 | 15/17 |
| Count | MiniCPM5-2B | 0/18 | 6/18 | none finished |
| Count | LFM2.5-8B-A1B | 0/18 | 12/18 | 13/18 |
| Identity | MiniCPM5-2B | 0/18 | 9/18 | 9/18 |
| Identity | LFM2.5-8B-A1B | 0/18 | 14/17 | 13/18 |
| Abstain | MiniCPM5-2B | 3/18 | 0/18 | 0/18 |
| Abstain | LFM2.5-8B-A1B | 6/16 | 1/17 | 0/16 |
| Long | MiniCPM5-2B | 0/12 | 0/12 | 0/12 |
| Long | LFM2.5-8B-A1B | 0/11 | 0/3 | 1/5 |

### Long series

This batch cannot show whether a file route helps with long series. No attempt by either
model requested a second history page, although every series needs at least two. Reading
a complete series in context was therefore never observed.

- **LFM2.5-8B-A1B** timed out in 9 of 12 raw and 7 of 12 repaired attempts. The
  missingness bounds run from −66.7 to +66.7 points. Only two pairs are complete, and
  neither has a pass, so the complete-pair difference is 0.0.
  With both routes available, it paged in 9 attempts and inspected in 3. Paging
  prompts reached about 79,000 tokens, because some attempts fetched the first page twice. The single pass used inspection.
  All 16 timeouts came after a history page was in the prompt, and the server logs show no
  errors. The server reported no cached tokens in any of this model's 736 responses, so
  each turn processed the whole prompt again. The request ID at the start of every
  prompt may contribute. The timeouts therefore partly reflect this harness.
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

*Exploratory:* in 6 LFM2.5-8B-A1B attempts (3 raw, 3 repaired) the model wrote the exact
correct abstention as message text instead of calling finish. The harness answered with
"no valid tool call". Three of those attempts then hit the action limit, two named a
target and one gave the right reason with an extra field. This is not
clear evidence that it recognized an unresolvable order: it also wrote an abstention as
text in three attempts whose order could be resolved (telemetry case 8620, long cases
3194 and 3468).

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
within a case. They do not add independent cases. They differ only in request ID and
schedule position. For MiniCPM5-2B, 3 to 15 of 18 telemetry attempts therefore means 1 to
5 of six cases, and 6 to 0 count attempts means 2 to 0 cases.

LFM2.5-8B-A1B hit the token cap in 29 of 736 responses. MiniCPM5-2B never did.

Tokens per response, as prompt range; generated median (maximum):

| Family | Model | Direct | Raw | Repaired |
|---|---|---:|---:|---:|
| Telemetry | MiniCPM5-2B | 216–221; 8 (45) | 853–1,466; 38 (91) | 927–1,541; 18 (94) |
| Telemetry | LFM2.5-8B-A1B | 216–220; 764 (2,048) | 713–1,688; 613 (2,035) | 786–1,536; 637 (2,048) |
| Count | MiniCPM5-2B | 110–120; 6.5 (7) | 596–1,434; 7 (43) | 669–1,776; 42 (43) |
| Count | LFM2.5-8B-A1B | 106–113; 563 (902) | 454–1,117; 632 (2,048) | 527–1,000; 624 (1,883) |
| Identity | MiniCPM5-2B | 161–167; 17 (19) | 718–1,048; 22.5 (40) | 791–1,223; 18 (40) |
| Identity | LFM2.5-8B-A1B | 157–161; 620 (983) | 573–1,082; 411 (1,368) | 645–1,069; 648 (2,048) |
| Abstain | MiniCPM5-2B | 162–220; 8 (35) | 718–1,343; 37 (93) | 790–1,510; 18 (69) |
| Abstain | LFM2.5-8B-A1B | 156–220; 772 (1,971) | 573–1,185; 716 (2,048) | 645–1,552; 567 (2,048) |
| Long | MiniCPM5-2B | 217–222; 8 (8) | 895–1,284; 38 (70) | 1,003–37,592; 38 (93) |
| Long | LFM2.5-8B-A1B | 217–222; 722.5 (1,721) | 754–75,157; 739.5 (2,048) | 860–79,239; 629 (2,048) |

Counts use each model's own tokenizer and must not be compared between models.

## What this supports

- On these six telemetry cases, offering the shortcut greatly improved verified
  success for MiniCPM5-2B. The direction holds when any one case is left out.
- The same change removed all of MiniCPM5-2B's correct count answers, which came from two cases. An added tool
  should be tested on tasks that do not need it.

It does not support a general benefit across models, a ranking of the two models, or
any claim about real plants or a live AssetOpsBench system.

## Limitations

- The cases are synthetic, share construction rules and were chosen to expose
  specific failures.
- Development cases informed four rounds of design changes before the freeze. The
  study cases were not run before then.
- Questions ask the model to return JSON, while the tool arms must submit through
  finish. In 8 failed LFM2.5-8B-A1B attempts the exact correct answer appeared only as
  message text: 3 raw and 3 repaired in abstain, 1 raw and 1 repaired in telemetry. In
  two more (count, 1 raw and 1 repaired) the right number appeared in text before a
  different one was submitted.
- The comparison is between whole interfaces. The extra tool also changes the prompt.
- The detector is a simple threshold on synthetic records. The live CouchDB route was
  never tested.
- Two small 4-bit checkpoints were tested on one machine.

## Reproducing the figures

Anyone can recompute every table from the redacted records:

```bash
python3 -m experimental.industrial.dataset verify
```

With the local batch in place:

```bash
.venv-mlxlm/bin/python -m experimental.industrial report m4-v5
.venv-mlxlm/bin/python -m experimental.industrial.breakdown m4-v5
```

The first command produces the paired statistics and attempt statuses. The second,
[breakdown.py](breakdown.py), produces the abstention figures, tool-use counts, long
routes, token figures and the calculation without the evidence rule. It was written
after the results were known. Both first run the replay checks described above.
