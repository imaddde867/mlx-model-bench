# AssetOpsBench pilot

Pre-registered in [PROTOCOL.md](PROTOCOL.md). Mac only. Each stage is one command
from the repo root, resumable, and writes under `results/aob-pilot/`.

```bash
aob/run.sh setup      # AOB at 7f1c092, CouchDB (Docker/OrbStack), pinned MLX venv, sha-gated weights
aob/run.sh smoke      # per model: tool-call probe + one unscored scenario-1 run
aob/run.sh sessions   # 36 scored runs, pre-registered order (skips finished runs)
aob/run.sh score      # AOB static_json evaluation, then aob/analyze.py -> summary.md
```

After `score`, fill the `effort` column of `results/aob-pilot/ratings_blind.csv`
(0-3, scale in PROTOCOL.md) without opening `ratings_key.json`, then run
`python3 aob/analyze.py` again.

Raw logs (`results/aob-pilot/logs/`) stay local; run records, trajectories,
reports and the summary are committed as evidence.

For post-hoc scoring, execution and reference checks see the [WOSR replay audit](WOSR-AUDIT.md).
