# Evidence trace for `main.tex`

Every number in the paper, and the committed file it comes from. If a number
changes in the paper, change it here in the same commit.

| Paper claim | Value | Source |
|---|---|---|
| Roster parameters | 7.46B / 2.52B / 4.11B / 8.47B (~1.3B active) | `registry.py` (`python3 registry.py`) |
| bpw range | 4.50 to 8.53 | `registry.py`, `results/COMPARE.md` |
| Pins | mlx 0.32.4, mlx-lm 0.32.2 | `REPORT.md` header, every result row |
| Provenance for all checkpoints | 12/12 sha256-verified | `results/<model>/p0/*-provenance.json`; commit `7ab614b` |
| Template trap | 34 vs 27 prompt tokens | `P0.md` §"Chat template controls" |
| Spark thinking default on | `enable_thinking \| default(true)` | `AGENTS.md` §"Chat template controls", `registry.py` |
| Warm-prefix TTFT | 0.094 s [0.091-0.104], 8,333 prompt / 6 generated tokens, vs 14.4 s cold HTTP at 8,341 (~150x) | `REPORT.md` §1.5; `results/nemotron-3.5-bolt/mlx-4bit-http-cached/summary.json` |
| OptiQ engine failure | 10.5 GiB request vs 8.88 GiB per-allocation limit | `P0.md` §"Verdicts" |
| Complete-trial rule | warm-up + 5 kept trials | `bench.py` (`MIN_PUBLISHABLE_TRIALS`), commit `bd42da9` |
| Blind slot check | warning at >= 1.0-point spread | `score_quality.py:131`, commit `956868d` |
| Offline tests | 265 | `python3 -m unittest discover -s tests` (2026-12-02: 265 OK) |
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
| Slot means | 9.75 to 11.12, spread 1.37 | same |
| Token caps | 1,536 vs 384 | same |
| Conditions, October | 20/20 sessions flagged; swap 2.313 to 4.077 GB; thermal "unavailable" in 20 sessions was a harness misread (fixed in 9b7eeec) | `results/replicated/m4-4bit-20261029/REVIEW.md`, `STATISTICS.md` §8; fix: `git show 9b7eeec` |
| Conditions, December | 20/20 sessions flagged busy (other process >= 15% CPU, `sysinfo.WARN_OTHER_CPU_PCT`), mainly indexing; swap 0.0 GB and `cpu_speed_limit_pct` 100 in all 460 snapshots | every `cpu_speed_limit_pct` record under `results/replicated/m4-4bit-clean-20261202/sessions/` (October: 460 records, swap 2.313-4.077, limit null); caveats in each `session.json` |
| Study agreement | max per-cell difference 2.19% of October / 2.24% of December, quoted as "less than 2.3%" (MiniCPM long, 14.900 -> 14.573 s) | both `REPLICATED_STUDY.md` main tables; recomputed with `make_figure.collect` on both session folders |
| Second study setup | same prompts, settings, checkpoints; differs in seed, schedule, source commit (9b7eeec) and OS (macOS 27.0.1 -> 27.2.1) | both `plan.json` files |
| Ladder rungs | release gates (a) to (f) | `STATISTICS.md` §6 |
| AssetOpsBench scope | tool-using agents, industrial asset operations and maintenance | arXiv 2506.03828 (verify before submitting) |
| LFM long generated tokens | 290 | `REPLICATED_STUDY.md`, main table |
| Short-prompt token counts | LFM 138 prompt / 153 generated; MiniCPM 139 / 4 | same |
| Checkpoint identity in text | Nemotron 4-bit third-party `rapid-mlx` 4.50 bpw; MiniCPM5 vendor 4.55; LFM2.5 vendor 4.58, 8.47B total / ~1.3B active (vendor label) | `registry.py`, `results/COMPARE.md` |
| Decode-short tokens | LFM 53 prompt / 256 generated; MiniCPM 55 / 256 | `results/<model>/mlx-4bit-inproc/summary.json` |
| Repeat ran faster while `loaded` | 86.1 vs 70.9 tok/s | `results/COMPARE.md`, repeat table |
| Replication scope | 5 sessions per model per study, plain 4-bit only | both `plan.json` files |
| CI scope | regenerates `results/COMPARE.md` and `audit_p3_numeric.py --check` totals | `.github/workflows/offline-tests.yml` |
| Prefix cache found by inspection, then fixed | "valid after cache-bust fix" | `AGENTS.md` Status, P2 |
| Related work | 6 citations | `references.bib`; all six checked by web search 2026-12-02: HELM (TMLR 2023), MLPerf Inference (ISCA 2020), Madaan et al. (arXiv 2024), Miller (arXiv 2024), Wang et al. (ACL 2024, pp. 9440-9450), ABC (NeurIPS 2025 D&B) |
| Figure 1 values | December session medians, e.g. LFM 1.926 / 3.245 / 12.604 s | `python3 paper/aaai27-b2/make_figure.py` (prints them); matches `REPLICATED_STUDY.md` |
| LFM medium generated tokens | 189 | `REPLICATED_STUDY.md`, main table |
| Ladder status column | 4-bit rows: met, met, partly met, not met x4 | `python3 evidence_card.py --all`; asserted in `tests/test_evidence_card.py` |
| AOB scoring and reporting practice | strict exact-match `static_json` scorer; `llm_judge` for open-ended answers; "Record the dataset revision, configuration, and code commit" | github.com/IBM/AssetOpsBench README and `docs/static-json-evaluation.md`, read 2026-12-02 |
| CODS execution correlation | r = -0.13 public vs hidden execution | AOB README (verbatim) and arXiv 2605.08518 abstract |
| CODS planning correlation | r = 0.69 ("public and private" scores) | arXiv 2605.08518 abstract, confirmed by two independent searches 2026-12-02 |
| CODS composite-score sensitivity | "changing the scaling of one composite-score term would exchange the top two teams" | AOB README (verbatim) |
| Checkpoint size range | 1.43 to 9.02 GB | `registry.py` |
| LFM P3 accuracy budget | 1,024 vs 256 tokens | `registry.py` (`p3_budget_x=4`), `run_p3.py` |
| Template case model | Nemotron 4-bit (34 vs 27); Spark-X2.5 default on | `P0.md`, `AGENTS.md` |
