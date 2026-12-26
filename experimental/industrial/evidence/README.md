# Evidence for batch m4-v5

One redacted record for each of the 504 scheduled attempts behind [RESULTS.md](../RESULTS.md).
Check everything from a fresh clone, with Python 3.12 and no other packages:

```bash
python3 -m experimental.industrial.dataset verify
```

This checks the file hashes, rebuilds every request and compares its digest, re-executes
every tool call (including those in the 16 timeouts), re-grades each attempt and recomputes
every statistic in `summary.json`.

| File | Content |
|---|---|
| `attempts.jsonl` | One attempt per line, in schedule order |
| `fixtures.json` | The 28 synthetic cases with questions, records and answer key |
| `manifest.json` | Checkpoints and weight hashes, versions, host model, limits and schedule |
| `summary.json` | Paired analysis (`analysis`) and trace breakdowns (`breakdown`) |
| `SHA256SUMS` | Hashes of the four files above |

## Fields worth explaining

- `strict`, `verified`, `target`, `evidence`, `missing`: the grade and its basis, as defined
  in the [protocol](../PROTOCOL.md).
- `events`: message text, tool calls, request ID and digest, token usage, time and tool
  result for each response. A history page is stored as its digest, row count and next
  cursor. `verify` regenerates the page from the fixtures.
- `raw_sha256`: digest of the private record, equal to the seal written during the run. It
  lets the private copy be matched to this one later.
- `start_offset_s`: seconds since the first attempt started.

## What was left out

Fields are copied from an allowlist in [dataset.py](../dataset.py). Omitted are process names,
load averages, clock times, server and driver logs, warm-up responses, the timeout message
and the model's reasoning text (only its length is kept). The reasoning was never graded.
Claims that rest on server logs, such as what a server was doing when an attempt timed out,
cannot be checked from these files.

The export needs the private batch: `python -m experimental.industrial.dataset export m4-v5`.
Running it again on the same batch gives identical files.
