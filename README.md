# Local model bench — 16 GB Apple Silicon

Speed, TTFT, memory, accuracy and blind quality for the models that actually fit on a
16 GB Apple Silicon laptop, measured under one harness, one prompt set and one set of
controls. Apple M4 (10-core), macOS 27.0.1, MLX, `mlx-lm` 0.32.2.

Not a leaderboard. Every row carries its model, checkpoint, bits-per-weight, publisher,
prompt-token count and generation length, because none of those numbers mean anything
without them. What the study can and cannot conclude is written down in
[`MODELS.md`](MODELS.md#what-this-roster-cannot-tell-you).

## Paper and agent studies

- [Extended preprint](paper/arxiv/README.md), "What Can One Benchmark Support?" (December 2026):
  what this benchmark and two agent studies can and cannot support, with its build and check
  commands. The short paper accepted at the AAAI-27 Bench2Evidence Bridge stays at tag
  `aaai27-b2-submission`.
- [Synthetic maintenance study](experimental/industrial/RESULTS.md): 504 attempts on 28 fixed
  cases, with a [redacted record of each](experimental/industrial/evidence/README.md). These are
  not AssetOpsBench scores or deployment evidence.
- [AssetOpsBench pilot](aob/PROTOCOL.md) and its [scorer audit](aob/WOSR-AUDIT.md).

Recheck both studies from a clone with Python 3.12 and no model server:

```bash
python3 -m experimental.industrial.dataset verify
PYTHONPATH=. python3 paper/arxiv/check_preprint.py
```

## Which model should I try?

For this **10-core Apple M4 / 16 GB Mac**, start with the plain **4-bit**
checkpoints below. These are use-case candidates from measured tradeoffs,
not proven winners across coding, chat, reasoning and tool use.

| Your priority | Start with | Evidence and boundary |
|---|---|---|
| Compact, responsive local assistant; an IoT command-parser candidate | **MiniCPM5-2B**, `openbmb/MiniCPM5-2B-MLX` (vendor, 4.55 bpw) | Smallest allocator footprint and shortest short/medium retrieval response times in the replication. Device-command reliability has not been tested; the model should propose validated commands, not directly authorize actions. |
| Long-context retrieval and a reasoning-oriented candidate | **LFM2.5-8B-A1B**, `LiquidAI/LFM2.5-8B-A1B-MLX-4bit` (vendor, 4.58 bpw) | Shortest long-context response time in the replication. Its generated volume includes reasoning; this does not establish best coding or general reasoning quality. |
| Strictly formatted replies and structured-output experiments | **Nemotron 3.5 Bolt**, `rapid-mlx/NVIDIA-Nemotron-3.5-Bolt-E4B-MLX-4bit` (third-party, 4.50 bpw) | Passed every output-format check in the historical P3 set. JSON-format tool requests also passed, but that success is shared with the other plain-4-bit models and is not actual tool execution. |
| Most useful coding/tool agent | **No validated winner yet** | P3 tests JSON text, and P4 has no validated inference scores. Do not turn either into an agent-reliability claim. |

Spark-X2.5 remains a measured alternative (`abenzerps/Spark-X2.5-4B-MLX-4bit`,
third-party, 4.51 bpw). The current evidence does not establish a distinct
advantage for the options above; its coding/tool-use positioning is not a local
capability result. All four models remain in the reports.

**Numbers behind the first two choices.** Each time is the median of five
session medians, followed by the observed range of all 25 kept trials.
Token counts belong to each model's tokenizer; output includes stopping tokens.

| Model / checkpoint / publisher / bpw | Retrieval regime | Prompt → generated tokens | Response-end seconds: median; trial range | MLX allocator GB: median; trial range |
|---|---|---:|---:|---:|
| MiniCPM5-2B / `mlx-4bit` / vendor / 4.55 | short | 139 → 4 | 0.275; 0.273–0.293 | 1.646; 1.646–1.646 |
| LFM2.5-8B-A1B / `mlx-4bit` / vendor / 4.58 | long | 8,542 → 290 | 12.632; 12.497–13.587 | 5.779; 5.779–5.779 |

LFM is an MoE: 8.47B total parameters by tensor count. The vendor card states 8.3B total and 1.5B active.
Result rows recorded 1.3B active, an unsourced registry value; no measurement uses it.
Its first generated token may be reasoning, not the visible answer. Allocator
memory is not whole-process or system memory.

**Evidence strength:** the replication has five fresh sessions per model,
but all sessions carry background-CPU, swap and unavailable thermal-speed
warnings. Its three prompts ask the same retrieval question at different lengths.
Historical quality scores use a small convenience set; blind r1 has one rater,
position-bias warnings and unequal reasoning budgets. This supports a practical
shortlist, not a statistically proven general winner or safety certification.

[Replicated measurements and exploratory intervals](results/replicated/m4-4bit-20261029/REPLICATED_STUDY.md)
· [Independent evidence review](results/replicated/m4-4bit-20261029/REVIEW.md)
· [Historical quality, format and numerical results](REPORT.md#matrix-readout-and-scoring-distinctions)
· [Statistical scope](STATISTICS.md).

### LFM3 challenger — experimental

Vendor **LFM3-1.7B 4-bit** is being evaluated separately against MiniCPM5 using
an isolated runtime. Compatibility parity has passed on this M4; performance
and capability results are **pending**. It is not ranked in the guide above or
added to the frozen four-model roster. See the
[separate protocol](experimental/lfm3/STUDY_PROTOCOL.md).

## Roster

Four models, each at the **same three quantization tiers**, so a difference between rows is
a difference between models rather than between quantization budgets.

| Model | Params | 4-bit | OptiQ 4/8-bit | 8-bit (reference) | Status |
|---|---|---|---|---|---|
| NVIDIA Nemotron 3.5 Bolt E4B | 7.46B | 4.20 GB | 6.53 GB | 7.96 GB | 3 tiers reported · historical baseline caveat · blind r1 scored |
| OpenBMB MiniCPM5-2B | 2.52B | 1.43 GB | 1.94 GB | 2.68 GB | 3 tiers reported · blind r1 scored |
| XHToken Spark-X2.5-4B | 4.11B | 2.32 GB | 3.05 GB | 4.38 GB | 3 tiers reported · third-party plain quants · blind r1 scored |
| Liquid AI LFM2.5-8B-A1B | 8.47B | 4.85 GB | 5.47 GB | 9.02 GB | 3 tiers reported · reasoning tokens included · blind r1 scored |

The cross-model report covers the 12 in-process model/tier rows. Matrix run conditions are
`not recorded` for the historical runs that predate per-trial snapshots. The run operator recalls
many other apps were open; this may have slowed the measurements, but without system snapshots the
effect cannot be quantified or corrected.
The blind r1 comparison is exploratory and single-rater, and LFM receives a 4× quality token cap
because its reasoning block precedes its final answer. See [`REPORT.md`](REPORT.md) for the
results, caveats, strict-format versus numerical scoring distinction, and blind scores.

Per checkpoint there are three arms: `mlx_lm` in-process, `mlx_lm.server` over HTTP, and an
`mlx-optiq` engine arm attempted for every OptiQ checkpoint (it is unmeasurable for the
baseline — see [`P0.md`](P0.md) — and is recorded as unmeasurable rather than omitted when
it fails for a new model).

Three fairness notes, because they are the difference between a comparison and a collage:

- **Publisher provenance is part of the row.** Two models have vendor MLX conversions
  (MiniCPM5, LFM2.5); Spark has none at all, so two of its three tiers are community quants;
  Nemotron's are third-party. That is stated in every table those rows appear in.
- **The 8-bit tier exists because the baseline omitted it.** Nemotron publishes an 8-bit
  MLX file that the original study never ran. Comparing four models at 4-bit while testing
  whether only one of them gains from a wider quant would not be a fair test of the
  quantizer, so the baseline gets an 8-bit row too.
- **The tiers are not the same number of bits.** Bits-per-weight runs 4.50 → 8.53; OptiQ's
  premium over plain 4-bit ranges from +13% (LFM) to +56% (Nemotron). Any "OptiQ is better"
  claim has to survive that.

Full metadata, template-control traps and the comparability protocol:
[`MODELS.md`](MODELS.md). The registry that everything reads: [`registry.py`](registry.py).

## Files

| File | What |
|---|---|
| `REPORT.md` | the report: methodology, per-model results, cross-model comparison |
| `MODELS.md` | roster, verified metadata, option matrix, fairness protocol, limits |
| `DESIGN.md` | questions, arms, controls |
| `P0.md` | load tests; why `optiq serve` cannot run the baseline on 16 GB |
| `registry.py` | single source of truth: models, checkpoints, sizes, template controls |
| `run_bench.py` | one model end to end: fetch → p0 gate → p2 → p2-optiq → p3 |
| `fetch_all.py` | the whole roster at once, in parallel; verification stays in `run_bench.py` |
| `bench.py` | speed/TTFT/memory harness, one JSON per run |
| `tests/test_runner.py` | offline fixture-driven regression suite (Python standard library only) |
| `p0_load.py` | load gate: does this checkpoint run here, deterministically, at what cost |
| `p3_suite.py`, `run_p3.py` | the fixed 30 accuracy + 8 quality prompts and their runner |
| `blind.py`, `score_quality.py` | cross-model blind set (balanced slots) and scoring summary |
| `readiness.py` | offline go/no-go before the matrix (suite + preconditions + checklist) |
| `evidence_card.py` | which claim-evidence rungs each checkpoint's committed records support (`--all` for every checkpoint) |
| `sysinfo.py` | what else the machine is doing: swap, memory pressure, power, thermal, busiest processes. `python sysinfo.py` is the preflight; `bench.py` records the same snapshot per trial |
| `compare.py` | cross-model table (REPORT section 5) generated from committed rows, incl. the labelled weight-read proxy and TTFT spread |
| `visualize_p2.py` | the chart: every model on the same axes |
| `results/` | raw per-run JSON, one directory per model |

## Reproduce

Run the hardware-independent regression suite without models, MLX, network
access, or third-party test dependencies (also run by GitHub Actions on pushes
and pull requests):

```bash
python3 -m unittest discover -s tests -v
```

Needs a venv with `mlx-lm==0.32.2`, `mlx==0.32.4`, `matplotlib` (and `mlx-optiq==0.7.3`
in a separate venv to attempt the engine arm). No model is vendored: `registry.py` names
every Hub repo, and `--phase fetch` downloads and verifies them.

### Readiness check before the matrix

```bash
.venv-mlxlm/bin/python readiness.py --models minicpm5-2b --tiers 4bit --phase p2 \
  --evidence results --out results/runs/r2-minicpm
```

One offline go/no-go: checks verified P0 evidence at `--evidence` and output
collisions at `--out`, read-only. `--phase p2`, `p2-optiq`, and `p3` check only
that phase, supporting single-model runs without blind-scoring prerequisites.
`--phase all` also checks blind inputs. P2 requires five kept trials. Both the
runner and the benchmark CLI reject existing output paths before measuring. It loads no model,
runs no benchmark and uses no network. Prints `READY` (exit 0) or `NOT READY` with every
reason (exit 1), then the reproducibility checklist (host, runtimes, Hub revisions, prompt
sha256, generation settings, trials, output paths). Existing results, including the
historical `results/nemotron-3.5-bolt/*` baseline, count as collisions: narrow
`--models/--tiers` or use another `--out`. `p3/accuracy_summary.json` is merged per tier by `run_p3.py`, so it collides only for tiers
that already have an entry there; other tiers (e.g. the baseline 8-bit row, R3b) are not blocked by it.
`READY` does not imply an independently reviewed run. Keep published measurements
under `results/` immutable; use a unique output location for each rerun:

```bash
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b \
  --tiers 4bit --phase p2 --evidence results --out results/runs/r2-minicpm \
  --condition clean --max-spread 1.5
```

`--phase fetch` and `--phase p0` refresh records under `--evidence`;
P2/P3 only read those records. Historical results are never overwritten.

**To fetch fast, pull several checkpoints at once — not "with a faster transfer path".**
On the pinned `huggingface_hub` 2.3.0, `HF_HUB_ENABLE_HF_TRANSFER=1` does nothing but emit a
`FutureWarning` that `hf_transfer` is no longer used, and `HF_XET_HIGH_PERFORMANCE` does
nothing for these repos either: they are LFS, not Xet. Concurrency is the lever that does
exist. One stream tops out near 4.5 MB/s here, while six concurrent `snapshot_download`s
sustain 35–45 MB/s aggregate, which is the difference between ~15 minutes and hours for the
54 GB download roster (51 GiB on disk). Downloads resume, so a killed fetch costs only the
files in flight — and a half-written shard leaves an `.incomplete` marker that
`Checkpoint.available` reads as *not downloaded*, so nothing gets measured from a partial
file.

```bash
.venv-mlxlm/bin/python fetch_all.py --jobs 6          # every checkpoint, in parallel
.venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase fetch   # sha256 gate, per model

# inspect the matrix: tiers, sizes, bpw, publisher, what is already on disk
.venv-mlxlm/bin/python registry.py
.venv-mlxlm/bin/python bench.py --list

# one model, in order: fetch+sha256 gate, P0 gate, speed, engine arm, accuracy/quality
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase fetch
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase p0
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase p2
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase p2-optiq
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase p3

# or everything, stopping at the first gate that fails
caffeinate -i .venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase all

# restrict tiers: --tiers 4bit optiq-4bit   (8bit is the reference tier)
# chart, and the cross-model blind quality round
.venv-mlxlm/bin/python visualize_p2.py --include-http
.venv-mlxlm/bin/python blind.py --round r1
# fill results/blind-r1/scores.json from the template, score blind, then:
.venv-mlxlm/bin/python score_quality.py --round r1
```

Blind quality round r1 (four plain 4-bit rows; exploratory, single rater): see `results/blind-r1/`.
The scored summary warns of a 1.37-point spread across blind slots, above the 1-point position-bias
threshold. The results are a preference signal, not a ranking.

The repository was renamed from `nemotron-bolt-bench` when the study grew from one model to
four; its original single-model record is now section 1 of the report, unchanged.

## P4 — agent pilot (one unvalidated run)

The optional [P4 pilot](run_p4.py) includes 20 small simulated file-tool
tasks in [prompts/agent/tasks.json](prompts/agent/tasks.json): reading, searching,
comparing files and editing existing files. Tools operate only on in-memory
copies of fixture files. No shell, network, or real file modification occurs.

Tasks require exact final answers, required tool calls and exact final file
contents. Tool calls use a **JSON text protocol**, not native model API tool
calls. This is a pilot, not a representative agent benchmark or model ranking.
**One exploratory P4 run is recorded** (MiniCPM5-2B `mlx-4bit`, status `pilot_unvalidated` in `results/p4-round1/`); no P4 score is validated.

After checkpoint and P0 verification on the Mac:

```bash
.venv-mlxlm/bin/python run_p4.py --model minicpm5-2b \
  --checkpoints mlx-4bit --evidence results --out results/p4-pilot \
  --condition clean
```

Use a new `--out` directory for every round. Review the task outcomes, raw
answers, token budgets and system conditions before publishing. The pilot
records model inference wall time, first-turn TTFT and MLX allocator peaks;
it does not include simulated tool overhead or cold model-loading latency.
Do not combine P4 scores with P3 accuracy or blind r1 quality. Future
validation should include independent sessions, richer code/tool tasks,
native tool-call evaluation, and end-to-end wall time.

## Run conditions

Future runs should record whether other applications are open, rather than assume a clean
machine. The historical matrix rows have no per-trial snapshots; the operator recalls many apps
were open, which may have slowed them, but the impact cannot be reconstructed:

```bash
python sysinfo.py                                   # preflight: swap, memory pressure, power, thermal, busiest processes
.venv-mlxlm/bin/python bench.py ... --condition loaded     # or: clean
.venv-mlxlm/bin/python run_bench.py --model minicpm5-2b --phase p2 \
    --condition clean --max-spread 1.5 --out results/rerun-clean
# unstable trials are non-publishable and return a nonzero exit status
python compare.py                                   # cross-model table; TTFT spread column flags unsteady rows
```

Each trial file records `started_at` and a `system` snapshot taken just before its timed
window; each summary records `condition`, `condition_caveats` and per-prompt `spread_ratio`.
Rows recorded before this existed show `condition: not recorded`; `compare.py` recomputes
their spread from the per-trial files. Do not interpret historical rows as clean runs or apply an
estimated slowdown; no such estimate can be supported by the available records.

## Pins

`mlx-lm` 0.32.2 · `mlx` 0.32.4 · `mlx-optiq` 0.7.3 (requires `mlx-lm <0.33`) · Python 3.12.10.
One venv per engine so neither can silently upgrade the other. Versions are recorded inside
each result row, never only in prose.

## Replicated 4-bit performance follow-up (issue #34)

The historical P2 trial medians do not provide independent between-session uncertainty.
[SESSION_PROTOCOL.md](SESSION_PROTOCOL.md) documents the new five-block, 20-session,
Mac M4-only experiment. `replicated.py` reuses `bench.py` and its checkpoint
integrity gate, assigns unique session IDs, records observed machine conditions
separately from the operator label, verifies immutable evidence and only then
computes paired session-level uncertainty. GitHub CI runs **offline tests only**.
The first run completed on 2026-10-29: all 20 sessions validate. Its results and
condition caveats are linked in the use-case guide above. This is an exploratory
retrieval study; it does not validate general chat, coding or agent superiority.

Run the offline checks with `python3 -m unittest discover -s tests -v`.
