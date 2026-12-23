#!/usr/bin/env python3
"""Extract supplement.json from the local raw records of the 2026-12-21 reviewer runs.

Reads the git-ignored round-2/round-3 logs and results/review-20261221T0010Z, so it
runs only on the Mac that holds them. Prints nothing private: counts, times, hashes.
"""
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results"
FRESH = RES / "review-20261221T0010Z"
LINE = re.compile(r"^(\S+ [\d:]+),\d+ - INFO - Prompt processing progress: (\d+)/(\d+)", re.M)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def long_prefills(rnd, session, log):
    """Prompts above 50,000 tokens the server processed before this run's 900 s limit."""
    rec = json.loads((RES / rnd / f"minicpm5-2b/{session}/runs/stirrup_no_code_3.json").read_text())
    start = datetime.fromisoformat(rec["started"])
    limit = start + timedelta(seconds=900)
    out = []
    for stamp, done, total in LINE.findall(log.read_text(errors="replace")):
        at = datetime.fromisoformat(stamp).astimezone()  # the log uses the Mac's local time
        done, total = int(done), int(total)
        if total < 50_000 or not start <= at <= limit:
            continue
        if not out or out[-1]["prompt_tokens"] != total:
            out.append({"prompt_tokens": total, "first_progress_s": int((at - start).total_seconds())})
        out[-1].update(processed=done, last_progress_s=int((at - start).total_seconds()))
    return {"status": rec["status"], "log_sha256": sha(log), "prefills": out}


def same_answers(tag):
    old_p = RES / f"nemotron-3.5-bolt/p3/{tag}-results.json"
    new_p = FRESH / f"nemotron-3.5-bolt/p3/{tag}-results.json"
    old, new = json.loads(old_p.read_text()), json.loads(new_p.read_text())
    out = {"historical_sha256": sha(old_p), "repeat_sha256": sha(new_p)}
    for key in ("accuracy_runs", "quality_runs"):
        a, b = ({r["id"]: r["response"] for r in d[key]} for d in (old, new))
        assert a.keys() == b.keys()
        out[key] = {"identical": sum(a[i] == b[i] for i in a), "total": len(a)}
    if tag == "mlx-4bit":  # the checkpoint rated in blind round r1
        rated = {v for p in json.loads((RES / "blind-r1/prompts.json").read_text())
                 for v in p.values() if isinstance(v, str)}
        out["quality_repeats_found_in_blind_r1"] = sum(r["response"] in rated for r in new["quality_runs"])
    return out


def conditions(cell):
    trials = [json.loads(p.read_text()) for p in sorted((FRESH / cell).glob("*-trial*.json"))]
    swap = [t["system"]["swap_used_gb"] for t in trials]
    busy = {}
    for t in trials:
        for proc in t["system"]["top_cpu"]:
            if proc["cpu_pct"] >= 15:
                busy.setdefault(proc["proc"], []).append(proc["cpu_pct"])
    return {"trials": len(trials), "swap_used_gb": [min(swap), max(swap)],
            "processes_at_or_above_15_pct_cpu": {k: [min(v), max(v), len(v)] for k, v in sorted(busy.items())}}


doc = {
    "scenario3_prefills": {
        f"{rnd}/{s}": long_prefills(rnd, s, RES / rnd / "logs" / name.format(s))
        for rnd, name in (("aob-pilot-r2", "minicpm5-2b-{}-server.txt"),
                          ("aob-pilot-r3", "minicpm5-2b-{}-stirrup_no_code_3-server.txt"))
        for s in ("s1", "s2", "s3")},
    "nemotron_answers": {t: same_answers(t) for t in ("mlx-4bit", "optiq-4bit")},
    "repeat_conditions": {c: conditions(c) for c in (
        "lfm2.5-8b-a1b/mlx-4bit-inproc", "minicpm5-2b/mlx-4bit-inproc",
        "nemotron-3.5-bolt/mlx-4bit-http", "nemotron-3.5-bolt/mlx-4bit-http-cached")},
}
Path(__file__).with_name("supplement.json").write_text(json.dumps(doc, indent=1) + "\n")
