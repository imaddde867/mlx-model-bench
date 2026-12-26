# Evidence trace for `main.tex`

Every number in the paper, and the committed file it comes from. If a number
changes in the paper, change it here in the same commit.

| Paper claim | Value | Source |
|---|---|---|
| Roster parameters | 7.46B / 2.52B / 4.11B / 8.47B by tensor count; LFM2.5 vendor label 8.3B total, 1.5B active | `registry.py` (`python3 registry.py`); LiquidAI/LFM2.5-8B-A1B model card, read 2026-12-25. The registry and result rows carry an unsourced 1.3B |
| bpw range | 4.50 to 8.53 | `registry.py`, `results/COMPARE.md` |
| Pins | mlx 0.32.4, mlx-lm 0.32.2 | `REPORT.md` header, every result row |
| Provenance for all checkpoints | 12/12 sha256-verified | `results/<model>/p0/*-provenance.json`; commit `7ab614b` |
| Template trap | 34 vs 27 prompt tokens | `P0.md` §"Chat template controls" |
| Spark thinking default on | `enable_thinking \| default(true)` | `AGENTS.md` §"Chat template controls", `registry.py` |
| Warm-prefix TTFT | 0.094 s [0.091-0.104], 8,333 prompt / 6 generated tokens, vs 14.4 s cold HTTP at 8,341 (~150x) | `REPORT.md` §1.5; `results/nemotron-3.5-bolt/mlx-4bit-http-cached/summary.json` |
| OptiQ engine failure | 10.5 GiB request vs 8.88 GiB per-allocation limit | `P0.md` §"Verdicts" |
| Complete-trial rule | warm-up + 5 kept trials | `bench.py` (`MIN_PUBLISHABLE_TRIALS`), commit `bd42da9` |
| Blind slot check | warning at >= 1.0-point spread | `score_quality.py:131`, commit `956868d` |
| Offline tests at submission | 273 | `python3 -m unittest discover -s tests` (2026-12-06: 273 OK) |
| Replicated design | 5 blocks x 4 models, fresh process, median of 5 session medians; two studies, reported separately | `results/replicated/m4-4bit-clean-20261202/REPLICATED_STUDY.md` (December, quoted); `results/replicated/m4-4bit-20261029/REPLICATED_STUDY.md` (October) |
| LFM long response | 12.604 s (October 12.632), 8,542 prompt / 290 generated tokens | `results/replicated/m4-4bit-clean-20261202/REPLICATED_STUDY.md`, main table |
| Nemotron long response | 14.356 s (October 14.462), 8,369 prompt / 4 generated tokens | same file |
| LFM short response | 1.926 s (October 1.943), 138 prompt / 153 generated tokens | same file |
| MiniCPM short response | 0.275 s (October 0.275), 139 prompt / 4 generated tokens | same file |
| Strict vs audited arithmetic | LFM 4/12 vs 12/12; Nemotron 6/12 vs 6/12 | `REPORT.md` §"Matrix readout"; `python3 audit_p3_numeric.py --check` |
| Function-call JSON ceiling | 11 of 12 rows at 10/10 (Spark OptiQ 9/10) | `REPORT.md` §"Matrix readout" |
| Decode repeat | 86.1 [82.6-86.6] vs 70.9 [69.8-73.1] tok/s, +21.4%, labelled `loaded` | `results/COMPARE.md`, repeat table |
| Cross-model decode, original | MiniCPM 69.0, LFM 70.9 tok/s | `results/COMPARE.md` |
| Blind totals | LFM 91/120; others 80 to 82 | `REPORT.md` §"Blind quality round r1"; `results/blind-r1/summary.json` |
| Slot means | 9.75 to 11.125, spread 1.375 (summary prints 11.12 and 1.37) | same |
| Token caps | 1,536 vs 384 | same |
| Conditions, October | 20/20 sessions flagged; swap 2.313 to 4.077 GB; thermal "unavailable" in 20 sessions was a harness misread (fixed in 9b7eeec) | `results/replicated/m4-4bit-20261029/REVIEW.md`, `STATISTICS.md` §8; fix: `git show 9b7eeec` |
| Conditions, December | 20/20 sessions flagged busy (other process >= 15% CPU, `sysinfo.WARN_OTHER_CPU_PCT`), mainly indexing; swap 0.0 GB and `cpu_speed_limit_pct` 100 in all 400 snapshots | 18 trial snapshots including warm-ups and two boundary snapshots per session (October also has 400, swap 2.313-4.077, limit null); caveats in each `session.json` |
| Study agreement | max per-cell difference 2.19% of October / 2.24% of December, quoted as "less than 2.3%" (MiniCPM long, 14.900 -> 14.573 s) | both `REPLICATED_STUDY.md` main tables; recomputed with `make_figure.collect` on both session folders |
| Second study setup | same prompts, settings, checkpoints; differs in seed, schedule, source commit (9b7eeec) and OS (macOS 27.0.1 -> 27.2.1) | both `plan.json` files |
| Ladder rungs | release gates (a) to (f) | `STATISTICS.md` §6 |
| AssetOpsBench scope | tool-using agents, industrial asset operations and maintenance | arXiv 2506.03828 (verify before submitting) |
| LFM long generated tokens | 290 | `REPLICATED_STUDY.md`, main table |
| Short-prompt token counts | LFM 138 prompt / 153 generated; MiniCPM 139 / 4 | same |
| Checkpoint identity in text | Nemotron 4-bit third-party `rapid-mlx` 4.50 bpw; MiniCPM5 vendor 4.55; LFM2.5 vendor 4.58, 8.47B total / 1.5B active (vendor card) | `registry.py`, `results/COMPARE.md` |
| Decode-short tokens | LFM 53 prompt / 256 generated; MiniCPM 55 / 256 | `results/<model>/mlx-4bit-inproc/summary.json` |
| Repeat ran faster while `loaded` | 86.1 vs 70.9 tok/s | `results/COMPARE.md`, repeat table |
| Replication scope | 5 sessions per model per study, plain 4-bit only | both `plan.json` files |
| CI scope | regenerates `results/COMPARE.md` and `audit_p3_numeric.py --check` totals | `.github/workflows/offline-tests.yml` |
| Prefix cache found by inspection, then fixed | "valid after cache-bust fix" | `AGENTS.md` Status, P2 |
| Related work | 6 citations | `references.bib`; all six checked by web search 2026-12-02: HELM (TMLR 2023), MLPerf Inference (ISCA 2020), Madaan et al. (arXiv 2024), Miller (arXiv 2024), Wang et al. (ACL 2024, pp. 9440-9450), ABC (NeurIPS 2025 D&B) |
| Figure 1 values | December session medians, e.g. LFM 1.926 / 3.245 / 12.604 s | `python3 paper/aaai27-b2/make_figure.py` (prints them); matches `REPLICATED_STUDY.md` |
| LFM medium generated tokens | 189 | `REPLICATED_STUDY.md`, main table |
| Ladder status column | Authors’ synthesis across 12 identity and in-process load checks, four replicated checkpoints, four blind-rated checkpoints and two pilot agents | Per-checkpoint output from `python3 evidence_card.py --all` and study-specific records below |
| AOB scoring and reporting practice | `static_json` exact match after normalization; `llm_judge` for open-ended answers; "Record the dataset revision, configuration, and code commit" | github.com/IBM/AssetOpsBench README and `docs/static-json-evaluation.md`, read 2026-12-02 |
| CODS execution correlation | r = -0.13 public vs hidden execution | AOB README (verbatim) and arXiv 2605.08518 abstract |
| CODS planning correlation | Spearman 0.69, n = 20; execution -0.13, n = 13, p = 0.71 | arXiv 2605.08518 §3.2 and Table 3, read 2026-12-25. Its Appendix F.4 gives 0.62 for planning without explaining the difference |
| CODS composite-score sensitivity | "changing the scaling of one composite-score term would exchange the top two teams" | AOB README (verbatim) |
| Checkpoint size range | 1.43 to 9.02 GB | `registry.py` |
| LFM P3 accuracy budget | 1,024 vs 256 tokens | `registry.py` (`p3_budget_x=4`), `run_p3.py` |
| Template case model | Nemotron 4-bit (34 vs 27); Spark-X2.5 default on | `P0.md`, `AGENTS.md` |
| AOB pilot setup | commit `7f1c092`; scenarios 1 to 3 (only ones with shipped ground truth); scenario 3 needs `iot` and `tsfm`; temperature 0; Stirrup `--no-code` vs `direct-llm`; 3 sessions, fresh server, counterbalanced; 900 s limit; 36 runs per round; unmodified `static_json` | `aob/PROTOCOL.md` §"Fixed setup", `aob/pilot.json`, `results/aob-pilot-r2/schedule.json` |
| AOB checkpoints | LFM2.5 `mlx-4bit` vendor 4.58 bpw; MiniCPM5 `mlx-4bit` vendor 4.55 bpw | `aob/pilot.json`, `registry.py` |
| AOB decision rules | rung counts only if all 3 sessions; agent reliability stays not met with 3 scenarios | `aob/PROTOCOL.md` §"Decision rules" |
| AOB Table 2 cells | Passed/completed/scheduled by tool scenario: LFM2.5 3/3/3, 0/3/3, 0/3/3; MiniCPM5 1/1/3, 2/2/3, 0/0/3. Tool totals 3/9/9 and 3/3/9. No-tool totals 0/9/9 and 0/4/9. | Round 2 `*/s*/runs/*.json` (scheduled and status), joined to `*/s*/reports/_aggregate.json` (strict pass) by model, session and run ID |
| AOB MiniCPM5 incomplete | 11: 3 scenario-3 tool timeouts, 3 other tool-agent errors, 5 baseline errors | `results/aob-pilot-r2/summary.json` (`rows[].status`) |
| AOB round 1 faults | no CouchDB credentials (every `iot` call "the data source does not exist or is unreachable"); prompt cache 10 sequences = 9.74 GB, Metal OOM; 13 of 18 MiniCPM5 runs errored | `aob/PROTOCOL.md` §"Changes after the first scored run" (round-1 entry); `results/aob-pilot/summary.md` |
| AOB round 2 changes | only the two fixes plus the IoT gate | `aob/PROTOCOL.md` (round-1 entry); `results/aob-pilot-r2/iot_gate.json` |
| AOB timeout cascade | one scenario-3 timeout per MiniCPM5 session at ~53k tokens (prefill 49152/53037 interleaved with 510/514, then Metal "Insufficient Memory"); 8 of 11 incomplete runs follow a timeout | `aob/PROTOCOL.md` (round-2 entry); server logs `results/aob-pilot-r2/logs/minicpm5-2b-s*-server.txt` (git-ignored, local only); run order from `runs/*.json` `started` |
| AOB post-hoc label | `not_measured_server_dead`: error, 404, <= 10 s, after a timeout in the same model session; 5 runs | `aob/analyze.py` (`label_server_dead`, reads `results/aob-pilot-r2/server_dead_evidence.json`: client 404 line and server access-log 404 lines per unfinished run, extracted once with `--extract-evidence`), `tests/test_aob.py`; `results/aob-pilot-r2/summary.md`, post-hoc line |
| AOB run counts per round | Rounds 1 and 2: 2 models x 2 agents x 3 scenarios x 3 sessions = 36; per model 18; per model and agent 9 (the "nine scheduled" runs). Round 3 (#44): MiniCPM5 only, all 18 round-2 runs, fresh server per run | `aob/PROTOCOL.md` (Fixed setup; 2026-12-16 entry), `aob/pilot.json`, `results/aob-pilot-r2/schedule.json`, `results/aob-pilot-r2/minicpm5-2b/s*/runs/*.json` (6 per session) |
| AOB stopping rule | no further rounds before submission, recorded after round 2 | `aob/PROTOCOL.md` (round-2 entry) |
| Successful server calls on passing runs | Every required server returned a non-error result in 6/6 round-2 passes and 5/5 round-1 passes. This tests server coverage only. | Both rounds’ trajectories, `aob/analyze.py` and summaries |
| AOB no-tool baseline | 0/18 in round 2, 13 completed (5 MiniCPM5 baseline errors) | `results/aob-pilot-r2/summary.md` (regenerate: `python3 aob/analyze.py results/aob-pilot-r2`); `summary.json` |
| AOB round 2 correction effort, completed tool-agent runs | One blinded rater, scores 0 to 3 in order: LFM2.5 (3, 3, 0, 3), MiniCPM5 (3, 0, 0, 0) | `aob/PROTOCOL.md` (Endpoints); `results/aob-pilot-r2/summary.md` (Correction effort), from `ratings_blind.csv`, `ratings_key.json`, and the recorded trajectories |
| AOB round 2 correction effort, incomplete tool-agent runs | Six scored 3 by rule, all MiniCPM5; zero incomplete LFM2.5 runs | `aob/PROTOCOL.md` (2026-12-05 rule); `results/aob-pilot-r2/summary.md` (Correction effort) |
| AOB LFM2.5 scenario 1 example | Site MAIN, work-order total 2, finish answer 2, strict pass | `results/aob-pilot-r2/lfm2.5-8b-a1b/s1/trajectories/stirrup_no_code_1.json` and corresponding aggregate score |
| AOB LFM2.5 scenario 2 | answer `\boxed{1}` vs gold `1` in s1 to s3; no finish call; 30 turns | `results/aob-pilot-r2/lfm2.5-8b-a1b/s*/trajectories/stirrup_no_code_2.json`, `reports/_aggregate.json` |
| AOB LFM2.5 scenario 3 | `CHILLER6` used after `iot__asset_ids` listed `Chiller 6`; `iot__materialize_iot` "is not a valid tool"; no `tsfm` call; 30 turns; answered observations 1, anomalies_found false in s1 to s3; gold 2876, true | `results/aob-pilot-r2/lfm2.5-8b-a1b/s*/trajectories/stirrup_no_code_3.json`, `s*/reports/_aggregate.json` (`details`) |
| AOB scenario 3 reference end | Reference 2020-06-26T11:14:36 (a record without the flow value); last flow value 2020-06-30T23:45:00, 435 values later than the reference end; official scorer rejects the corrected answer; no saved answer passes with it | `results/wosr-audit/reference.json`; `aob/WOSR-AUDIT.md` §1; recomputed 2026-12-25 from AOB `7f1c092` `shared/iot/chiller_6.json` |
| AOB scenario 3 feasibility | Corrects the earlier code reading, which missed this route. No tool is meant for exporting a series, but `register_feature` runs submitted Python (`src/servers/tsfm/engine/feature_runner.py` 27). A deterministic client used it to write the CSV, and `run_recipe` then analysed 2,876 values. CouchDB was an in-memory stand-in loaded from the scenario manifest. Neither model tried this. The answer would still fail on the reference end | [`aob/scenario3_route.py`](../../aob/scenario3_route.py), output [`aob/scenario3_route.json`](../../aob/scenario3_route.json); AOB `7f1c092` |
| AOB repeated sessions | LFM2.5 turn texts, tool inputs, tool outputs and answers are identical across s1 to s3 for all six agent and scenario cells of round 2. So are the completed MiniCPM5 cells of round 3 | `results/aob-pilot-r2/lfm2.5-8b-a1b/s*/trajectories/*.json`, ignoring ids and durations; round 3 from the private raw records |
| AOB timed-out agent kept running (round 2) | Each round-2 console log of a timed-out scenario-3 run contains the 404 "generation thread died", which the server sent only after the timeout. The string is absent in round 3, where the whole process group was stopped | Private raw records `aob-pilot-r2/logs/minicpm5-2b-s*-stirrup_no_code_3.txt` and the r3 counterparts; `aob/driver.py`, commit 19fa800 |
| AOB MiniCPM5 scenario 3 course | All six timed-out runs resolved `Chiller 6` and the sensor. `stream_extent` returned 2,876 records ending 2020-06-30T23:45:00. `history` was called twice, on either side of a context summary. No `run_recipe` call | Same private console logs; `aob/WOSR-AUDIT.md` §3 |
| Prompt sizes 53,304 and 53,037 | Tokens newly processed by the server, excluding the cached prefix. The agent reported 78.1 to 78.2% of a 100,000-token budget before summarizing | Server and console logs of the six runs |
| AOB LFM2.5 scenario 3 duration | 860.4, 855.8 and 882.8 s of 900 s | `wall_s` in `results/aob-pilot-r2/lfm2.5-8b-a1b/s*/runs/stirrup_no_code_3.json` |
| AOB protocol timing | Protocol committed 2026-12-04 15:33 UTC (ae63e76), first scored run 18:28 UTC. The branch was first pushed 2026-12-10 | `git log aob/PROTOCOL.md`; run records; repository activity log |
| AOB smoke-test wording | "a smoke test, not a benchmark result" | AOB `7f1c092`, `benchmarks/scenario_suite/open.yaml` 10-12 |
| AOB rating page | Showed the reference answer and an exact-match flag | `aob/rate_ui.py` 211-234 |
| AOB condition warnings | 36/36, 36/36 and 18/18 runs in rounds 1 to 3 | `warnings` in each run record |
| First token, short prompt | LFM2.5 0.203 s, MiniCPM5 0.226 s, Nemotron 0.286 s, Spark-X2.5 0.433 s | `results/replicated/m4-4bit-clean-20261202/REPLICATED_STUDY.md`, main table |
| Block gaps | October 509, 127, 247 and 247 s; December 6 to 7 s | `started_utc` and `ended_utc` in each `session.json` |
| Evidence cards | Rungs 1 and 2 met by 12/12; speed partly met by 4; nothing above. Accuracy and deployment return "not met" on every path | `python3 evidence_card.py --all`; `evidence_card.py` |
| OptiQ engine scope | Failed on the Nemotron checkpoint only | `P0.md`; `results/{lfm2.5-8b-a1b,minicpm5-2b,spark-x2.5-4b}/optiq-4bit-http-optiq-engine/summary.json` |
| Bits per weight | From decimal GB rounded to two places. Byte counts in the provenance files give 4.50 for MiniCPM5 4-bit (paper 4.55), 4.57 for LFM2.5 (4.58) | `registry.py`; `results/<model>/p0/*-provenance.json` |
| Bits per weight, byte check 2026-12-26 | Verified bytes of loaded `.safetensors` over registry parameters: 4.50 to 8.50, up to about 1% below the registry values. Excludes `optiq_vision.safetensors`, which `mlx_lm` does not load | `local_bytes` in `results/<model>/p0/*-provenance.json` |
| LFM2.5 load tests | All three tiers failed at 32 tokens and passed at 512 | `results/lfm2.5-8b-a1b/p0/attempt1-32tok/*.json` |
| Round-2 non-repetition | MiniCPM5 scenario 2: s1 28 turns and 49 calls, s2 11 and 11 | `results/aob-pilot-r2/minicpm5-2b/s{1,2}/trajectories/stirrup_no_code_2.json` |
| LFM2.5 finish calls | Scenario 1 finished on turn 30 of 30 in s1 to s3. Scenario 2 never called finish | `results/aob-pilot-r2/lfm2.5-8b-a1b/s*/trajectories/stirrup_no_code_{1,2}.json` |
| Template flag check | Gate compares template kwargs with the P0 row; P0 records the prompt-token count | `gates.py`, `p0_load.py` |
| AOB device rung | LFM2.5 met, MiniCPM5 not met; agent reliability not met for both | `results/aob-pilot-r2/summary.md` (regenerate: `python3 aob/analyze.py results/aob-pilot-r2`), verdicts |

## Reviewer experiments 2026-12-21

### #44. Server carryover

[Matched records](review-20261221/matched.json) at 4169a87 pair the same session and run ID. Counts are passed / completed / scheduled. Errors and timeouts count against the scheduled denominator. A missing evaluator result is null. Both agents used MiniCPM5-2B vendor mlx-4bit (4.55 bpw), temperature zero. Per-run input and output totals come from the evaluator and cover the whole invocation.

| Agent and scenario | Round 2 | Round 3 | Errors, R2 → R3 | Timeouts, R2 → R3 |
|---|---|---|---|---|
| Tool 1 | 1/1/3 | 3/3/3 | 2 → 0 | 0 → 0 |
| Tool 2 | 2/2/3 | 3/3/3 | 1 → 0 | 0 → 0 |
| Tool 3 | 0/0/3 | 0/0/3 | 0 → 0 | 3 → 3 |
| Direct 1 | 0/1/3 | 0/3/3 | 2 → 0 | 0 → 0 |
| Direct 2 | 0/2/3 | 0/3/3 | 1 → 0 | 0 → 0 |
| Direct 3 | 0/1/3 | 0/3/3 | 2 → 0 | 0 → 0 |

The IoT gate passed. The [runbook](../../aob/RERUN-r3.md) used the December 16 amendment at 19fa800d, AssetOpsBench 7f1c092 and unchanged static_json. Each of 18 distinct launch logs records a new listener on port 8090. The order matches round 2. Each invocation shared its server across tool calls. The driver also cleans up the process group on timeout, so attribution to server restart alone is uncertain. All eight errors became completions. All three 900-second timeouts persisted without trajectories or scores. Fifteen trajectories match fifteen scores. No rapid 404 exclusions apply. All runs had condition warnings. No new ratings or LFM trials. The device criterion remains unmet.

The server logs show where the three timeouts went ([supplement](review-20261221/supplement.json), `scenario3_prefills`). Seconds run from the start of the trial, and only progress before the 900 s limit counts.

| Session | 53,304-token prompt, first to last progress line | 53,037-token prompt, processed at the last line before the limit |
|---|---|---|
| R3 s1 | 102 to 518 s, complete | 34,816 at 887 s |
| R3 s2 | 103 to 516 s, complete | 36,864 at 885 s |
| R3 s3 | 102 to 504 s, complete | 38,912 at 882 s |

Round 2 shows the same two prompt sizes in all three sessions. Several shorter requests ran between them. In round 3 no earlier run had used the server, so requests left over from one cannot explain these timeouts. Machine state did persist between runs: swap in use before the three trials was 0.5, 2.1 and 2.5 GB. The logs do not show whether a longer limit would yield a completed or correct answer.

Local raw directory `results/aob-pilot-r3/` contains schedule.json, iot_gate.json, minicpm5-2b/s{1,2,3}/{runs,trajectories,reports}, server_dead_evidence.json and summary.json. Logs and rating materials stay local. The only post-session analysis change (cc22c01) defers reading a key until a valid effort rating exists.

### #45. Historical comparisons

[Plan and inventory](review-20261221/PLAN.md), [grader replay](review-20261221/regrade.json) and [fresh trials](review-20261221/historical.json). The latter records manifest revisions and hashes, token counts, timestamps and per-trial metrics. Local raw root is `results/review-20261221T0010Z/`. The directory ID dates the plan. Use row timestamps for collection. Apple M4 16 GB, macOS 27.2.1, Python 3.12.13, MLX 0.32.4, mlx-lm 0.32.2, Transformers 5.26.0 (OptiQ engine 5.12.1). All four registry P0 checks passed twice-generated output equality. Each speed cell excludes one warm-up and keeps five trials. Values are median [min, max]. Original OS, Python and Transformers were 27.0.1, 3.12.10 and 5.20.2 for the historical speed rows. Current hashes cannot authenticate earlier files or reconstruct background load.

| Cell and prompt/generated tokens | Historical | Loaded repeat with snapshots |
|---|---|---|
| Nemotron rapid-mlx third-party 4.50 bpw, cold HTTP 8341/6, seconds | 14.3888 [14.0881, 14.6016] | 16.0049 [15.9255, 16.1394] |
| Same, warm HTTP 8333/6, seconds | 0.0937 [0.0912, 0.1035] | 0.0934 [0.0875, 0.1016] |
| LFM2.5 vendor 4.58 bpw, 1.5B active (vendor card), 53/256, tok/s | 70.9 [69.8, 73.1], later loaded 86.1 [82.6, 86.6] | 81.8 [80.9, 82.0] |
| MiniCPM5 vendor 4.55 bpw, 55/256, tok/s | 69.0 [54.7, 71.7], later loaded 71.6 [71.4, 72.1] | 67.0 [65.4, 67.4] |

Cold trials had nonces and zero cached tokens. Warm trials reused 8332 after the warm-up. Six generated tokens support a first-token comparison only. The raw decode metric preserves COMPARE's definition. The spread between sessions persists. The omitted thinking flag again produced 34 prompt tokens and exhausted 24 generated tokens without passing sanity. Explicit false yielded 27/3 and answered 391. OptiQ 0.7.3 serving again failed during warm-up (11274289152 bytes requested, limit 9534832640), with zero kept trials.

The replay SHA-256 values refer to 19fa800d. For the two files whose local model path was redacted on main in #51, `sha256_after_path_cleanup` identifies the redacted copy. All other fields matched.

For each saved answer the triple is recorded, checker before 29c51b1, current strict checker. All 360 current verdicts agree with the recorded verdicts. For LFM vendor 4-bit arithmetic the older checker accepts 12/12, strict accepts 4/12 and the separate last-number diagnostic accepts 12/12. Nemotron rapid-mlx stays at 6/12. Replaying a permissive checker on later files is counterfactual. Fresh Nemotron accuracy under mlx-lm matched all original item verdicts for rapid-mlx (24/30, arithmetic 6/12) and mlx-community OptiQ weights (7.00 bpw, 25/30, arithmetic 7/12). Both scored 10/10 on JSON. Fresh quality responses remain unrated.

Conditions during these repeats, from the per-trial snapshots ([supplement](review-20261221/supplement.json), `repeat_conditions`): the LFM2.5 decode session had 1.993 GB of swap in use and `mediaanalysisd` at 212 to 227% CPU in all 25 trials. The MiniCPM5 session had 1.993 to 2.357 GB and 203 to 226%. Both Nemotron HTTP series had 1.829 GB of swap. The decode repeats are therefore contended measurements, not estimates of an idle machine.

All 76 fresh Nemotron answers (30 accuracy and eight quality prompts, two checkpoints) are byte-identical to the historical ones. The eight rapid-mlx quality answers also appear verbatim in the blind round r1 prompt file, so the text rated there matches the output of the verified weights. No rating was repeated.

Checks each cited historical cell lacked when it was recorded:

| Cited cell (first recorded, UTC) | Missing at the time | Now |
|---|---|---|
| Nemotron 4-bit HTTP cold and warm (Oct 24) | Hash and load-test gate (9e2e4db), complete-trial rule (bd42da9), transport-comparable timing fields (18da0f8), memory source (654402e), snapshots (e64c836), separate output per session (4b1b15c). The cold row already had a nonce | Repeated |
| Nemotron 4-bit and OptiQ task sets (Oct 24) | Same gate, versioned grader (29c51b1), recorded template flags and timestamp, snapshots (0a5814e) | Regraded and repeated |
| Template counts and OptiQ engine failure (Oct 24) | Hash and load-test gate | Repeated |
| LFM2.5 and MiniCPM5 4-bit decode (Oct 25) | Snapshots (e64c836), separate output per session (4b1b15c) | Repeated |
| Loaded decode repeats, LFM2.5 86.1 and MiniCPM5 71.6 tok/s (Oct 27) | Separate output per session (4b1b15c), correct thermal reading (9b7eeec). Snapshots were in place | Kept as recorded, with the December session beside them |
| The other ten task sets (Oct 25) | Snapshots (0a5814e). Gate and versioned grader were in place | Regraded only, since greedy verdicts do not use timing |
| Blind round r1 | Nemotron answers predate the gate | Text reproduced, ratings not repeated |
| October replicated study | Correct thermal reading (9b7eeec) | December study, reported separately |

The remaining ten in-process rows in `results/COMPARE.md` also lack snapshots. The paper quotes no timing from them. Only the Nemotron 4-bit row has a fresh control, on the long prompt.

### #46–48. Scope

Portability maps memory checks to discrete GPU measurements without claiming a CUDA run. The trace rule establishes tool coverage only. Value consistency and human interpretation remain proposed. One operator and rater, one device and three scenarios limit generalization. Round 3 repeats one checkpoint. The preflight suite passed 282 tests. Three resume tests and two redaction tests bring the revision suite to 287. The WOSR audit and industrial study bring it to 326 at ef55694, the commit the paper cites.

## Validation of the public copies

Run from the repository root with Python 3.12. Both commands validate 20 sessions offline.

```sh
python3 replicated.py validate results/replicated/m4-4bit-20261029
python3 replicated.py validate results/replicated/m4-4bit-clean-20261202
```

Commit e1741eb replaced the home directory with `<local>`. Against parent 206f7f1 we verified both original plan IDs and all 880 original artifact hashes. Only the path prefix changed in each plan and 400 artifacts per study. The original manifests remain intact. For each original plan ID, [replicated_redactions.json](../../replicated_redactions.json) pins the canonical digest of the redacted plan including its ID. Each session pin is `digest([session_manifest, evidence_hashes(session_directory)])` using [replicated.py](../../replicated.py). This binds the original manifest to the full redacted file set. Only offline validation and reporting accept these copies.

For conditions count each trial's `system` plus `observed.before` and `observed.after` in each session manifest. The same boundary observations appear again in `session_payload.json`, with the initial one also in `started.json`. These copies account for 60 duplicate entries in each study.

The standard timing and task gate checks the saved hashes and current sizes. Its P0 fingerprint covers weight filenames and expected hashes. Fetching identical weights leaves it unchanged. See [gates.py](../../gates.py) and [run_bench.py](../../run_bench.py).

At AssetOpsBench 7f1c092, `static_json` can reduce identifiers containing one number to that number ([scorer](https://github.com/IBM/AssetOpsBench/blob/7f1c092/src/evaluation/scorers/static_json.py), [example report](../../results/aob-pilot-r2/lfm2.5-8b-a1b/s1/reports/_aggregate.json)). Comparing passing answers directly with the scenario reference files yielded six literal matches in each of rounds 2 and 3. Every pass answered 2 for scenario 1 or 1 for scenario 2. No scenario 3 answer passed. The pinned mlx-lm 0.32.2 server defaults to ten cached sequences. Round 2 explicitly limited it to one.

### Post-hoc WOSR replay, separate from the submitted endpoint

[Methods, controls and reproducible comparisons](../../aob/WOSR-AUDIT.md).
The stricter answer contract preserved all 48 available round-1/2 verdicts.
All 11 passes had a matching terminal submission and source-consistent MAIN
records. In round 2, nine LFM2.5 tool responses were available for scoring,
but only three included a matching terminal submission. The scenario-3
reference end conflicts with the projected series. Correcting it alone
rescued no saved answer. Round 3 has only redacted records for this audit.
