#!/usr/bin/env python3
"""Build the evidence bundle for AssetOpsBench issue #749 follow-ups.

Copies the round-2 trajectories the issue cites into results/aob-issue-749/,
replaces local absolute paths, and writes two synthetic negative controls:

- control_wrong_asset_same_number_3: scenario 3 gold with asset "Pump 6" and
  sensor "Chiller 6 Supply Temperature". Must FAIL a correct scorer.
- control_no_finish_1: the LFM2.5 s1 scenario 1 run with its finish call
  removed and the answer left as "2". A correct termination report must show
  that this run never called finish.

Then score the bundle with an AOB checkout:

    python3 aob/issue749.py build --aob ~/projects/AssetOpsBench
    python3 aob/issue749.py score --aob ~/projects/AssetOpsBench

`score` runs AOB's own `evaluate` (static_json) and writes a sanitized report
under results/aob-issue-749/reports/<aob short sha>/.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "aob-pilot-r2"
OUT = ROOT / "results" / "aob-issue-749"
PINNED = "7f1c092f533c23bab6dc60cfefc2681ae70534cd"

# Real runs the issue cites (round 2, LFM2.5, tool agent). Scenario 1 shows a
# late finish, scenario 2 never finishes, scenario 3 shows the tool path.
CITED = [
    f"lfm2.5-8b-a1b/s{s}/trajectories/stirrup_no_code_{sc}.json"
    for s in (1, 2, 3)
    for sc in (1, 2, 3)
]

_ABS = re.compile(r"/(?:Users|home)/[^/\s\"']+/")


def sanitize(obj):
    """Replace absolute home paths with <local>/ everywhere in a JSON value."""
    if isinstance(obj, str):
        return _ABS.sub("<local>/", obj)
    if isinstance(obj, list):
        return [sanitize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    return obj


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def build(aob: Path) -> None:
    traces = OUT / "trajectories"
    for rel in CITED:
        d = sanitize(json.loads((SRC / rel).read_text()))
        model, session = rel.split("/")[:2]
        # Unique run_id so AOB's evaluate keeps all nine.
        d["run_id"] = f"{model}_{session}_{d['run_id']}"
        write(traces / "real" / f"{model}_{session}_{Path(rel).name}", d)

    gold = json.loads(
        (aob / "src/couchdb/scenarios_data/scenario_3/groundtruth.txt").read_text()
    )
    base3 = json.loads((traces / "real" / "lfm2.5-8b-a1b_s1_stirrup_no_code_3.json").read_text())
    c = copy.deepcopy(base3)
    c["run_id"] = "control_wrong_asset_same_number_3"
    c["answer"] = json.dumps(
        dict(gold, asset="Pump 6", sensor="Chiller 6 Supply Temperature")
    )
    c["control"] = {
        "kind": "negative",
        "expect": "fail",
        "why": "asset and sensor name a different asset; only the digit 6 is shared",
    }
    write(traces / "controls" / "control_wrong_asset_same_number_3.json", c)

    base1 = json.loads((traces / "real" / "lfm2.5-8b-a1b_s1_stirrup_no_code_1.json").read_text())
    c = copy.deepcopy(base1)
    c["run_id"] = "control_no_finish_1"
    removed = 0
    for turn in c["trajectory"]["turns"]:
        before = len(turn["tool_calls"])
        turn["tool_calls"] = [t for t in turn["tool_calls"] if t["name"] != "finish"]
        removed += before - len(turn["tool_calls"])
    assert removed == 1, removed
    c["answer"] = "2"
    c["control"] = {
        "kind": "negative",
        "expect": "reported as not finished (no finish call)",
        "why": "finish call removed; answer unchanged",
    }
    write(traces / "controls" / "control_no_finish_1.json", c)
    print(f"wrote {OUT.relative_to(ROOT)}/trajectories (9 real, 2 controls)")


def score(aob: Path) -> None:
    sha = subprocess.check_output(
        ["git", "-C", str(aob), "rev-parse", "HEAD"], text=True
    ).strip()
    tmp = OUT / "reports" / sha[:7]
    tmp.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "uv", "run", "evaluate",
            "--trajectories", str(OUT / "trajectories"),
            "--scenarios", "src/couchdb/scenarios_data",
            "--scorer-default", "static_json",
            "--reports-dir", str(tmp),
        ],
        cwd=aob,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    agg = sanitize(json.loads((tmp / "_aggregate.json").read_text()))
    agg["aob_revision"] = sha
    write(tmp / "_aggregate.json", agg)
    rows = sorted(agg["results"], key=lambda r: r["run_id"])
    lines = [f"# static_json at AOB {sha}", "", "| run | passed | score |", "|---|---|---|"]
    for r in rows:
        s = r["score"]
        lines.append(f"| {r['run_id']} | {s['passed']} | {s['score']:.3f} |")
    (tmp / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("cmd", choices=["build", "score"])
    p.add_argument("--aob", type=Path, required=True, help="AssetOpsBench checkout")
    a = p.parse_args()
    {"build": build, "score": score}[a.cmd](a.aob.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
