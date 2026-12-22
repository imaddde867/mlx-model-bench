# IoT and TSFM transport check

The [receipt](recipe-receipt.json) comes from an in-process replay of the
public scenario 3 sequence. The pinned upstream FastMCP tools handled
asset_detail, history and run_recipe. The database boundary used manifest
records in memory. TSFM stored its run index in memory and wrote the dense
labels to disk. This checks tool composition separately from the synthetic
agent comparison. It does not measure work-order selection, a Harbor trial,
live CouchDB, model behavior or field anomaly accuracy.

## Reproduce

From the benchmark root, use a fresh temporary checkout and isolated Python.
The recipe uses the upstream SubLOF example and needs no foundation weights.

```bash
tmp=$(mktemp -d)
git clone https://github.com/ibm-foundation/AssetOpsBench.git "$tmp/aob"
git -C "$tmp/aob" checkout --detach bcf7bbd951dcf45ceb93e49696c0d69561932ed0
uv run --isolated --no-project --python 3.12 \
  --with mcp==1.30.0 --with couchdb3==2.0.2 --with python-dotenv==1.2.2 \
  --with requests==2.32.5 --with pandas==2.2.3 --with numpy==2.3.5 \
  --with scipy==1.17.0 --with scikit-learn==1.7.2 --with scikit-base==1.0.2 \
  --with sktime==1.2.0 python -m experimental.industrial.pipeline \
  "$tmp/aob" "$tmp/check" --mode recipe
```

Compare series and label digests, counts and recipe. Each execution gets
a fresh upstream run ID and file name. The receipt records the names only.
The original host used Python 3.12 with packages added in a temporary
directory. Dependency or numerical differences need investigation before
pooling results. The CLI writes series.csv, an anomaly JSON and report.json
to a new destination. A failed check may retain partial files.

The CSV contains site, registry asset, timestamp and the exact measurement.
All three pages were traversed. Strict chronology, per-row identity and
a SHA-256 comparison to the independently projected fixture guard against
lost, repeated and altered values. Skipping missing flow values leaves
2,876 observations through June 30. The TSFM reader checked every value
within 1e-12 relative or absolute tolerance. The detector flags 298 positions.
Labels are verified as one binary integer per observation and hashed as one
byte per label, in order. The service response and saved label file must agree.
SubLOF fits and predicts on this series. The observed flag count is specific
to this recipe and is not a unique ground truth.

For live validation, use the same command with a fresh destination and
`--mode live` against a disposable, already provisioned scenario 3 database.
Set COUCHDB_URL, COUCHDB_USERNAME and COUCHDB_PASSWORD in the process
or the checkout's .env. The check never seeds or resets the database.
Credentials belong only in this separate preflight. It is still an in-process
MCP check. Live database validation remains outstanding.

Modes `fixture` (stdlib) and `reader` (adds the upstream CSV reader) also
support 7f1c092. Both simulate IoT paging and run only a transport sentinel
of flow strictly above 6200, chosen for a mixture of flags. In the synthetic
study the limit comes from each task. Neither threshold path invokes TSFM.
