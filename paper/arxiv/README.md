# What Can One Benchmark Support?

Extended preprint, December 2026. The accepted short paper remains at tag `aaai27-b2-submission`. The post-submission audit and synthetic experiment are separate extensions.

## Build and verification

From the repository root at evidence revision `7b9ba9983395c78189d01cbb01ba945f04f60c4a` or a descendant retaining those records, run

```bash
PYTHONPATH=. python3 paper/arxiv/check_preprint.py
bash paper/arxiv/build.sh
```

The check uses public files only. It requires Python 3.12 and no inference server. The build uses pdfLaTeX, BibTeX, tar and optionally pdftotext. It compiles the archive separately and checks the text when pdftotext is available. The only upload file is `build/arxiv-src.tar.gz`. Recheck the abstract and page count in arxiv-metadata.txt if editing.

## Known record issue

Until December 2026 a unit test appended two lines per run to the private round-1 log
`results/aob-pilot/logs/driver.txt`. The genuine log is its first 206 lines. Later lines
are test output and were left in place. No score or published figure uses them, and
the test now writes to a temporary directory.

## Evidence map

- Sections 2–4 use the benchmark and pilot records indexed in paper/aaai27-b2/EVIDENCE.md, results/wosr-audit, and aob/scenario3_route.json.
- Section 5 uses experimental/industrial/evidence with the two graders in dataset.py and reference_grader.py. Run `python3 -m experimental.industrial.dataset verify` for the upstream replay.
- Table 5 is an exploratory analysis of finished tool submissions reporting zero anomalies. The check partitions those reports using target-specific tool results. The stored count field alone does not establish a correct clearance.
- Section 6 uses all 36 leave-one-out combinations across the two six-case families. The calculation illustrates sensitivity to the task mix.
- Replay verifies the recorded actions and scores. The original generations, server state and private logs cannot be recovered from the public records.
