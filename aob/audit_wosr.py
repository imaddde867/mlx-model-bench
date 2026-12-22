"""Regrade saved answers and controls against one clean historical AOB checkout."""
import argparse
import csv
import json
import subprocess
import sys
from itertools import groupby, product
from operator import itemgetter
from pathlib import Path

from aob.wosr import compare, controls, execution, main_orders, telemetry

ROOT = Path(__file__).resolve().parents[1]
PINS = ("7f1c092f533c23bab6dc60cfefc2681ae70534cd", "b63a5bc2bd426aedfb0b5e2fd8da6dd0327b2108")


def load(path):
    return json.loads(path.read_text())


def scheduled(folder):
    config = load(ROOT / "aob/pilot.json")
    expected = set(product([m["id"] for m in config["models"]],
                           [f"s{i+1}" for i in range(config["sessions"])],
                           config["agents"], config["scenarios"]))
    for row in load(folder / "summary.json")["rows"]:
        key = tuple(row[k] for k in ("model", "session", "agent", "scenario"))
        expected.remove(key)
        model, session, agent, scenario = key
        run = f"{agent}_{scenario}"
        base = folder / model / session
        path = base / "trajectories" / f"{run}.json"
        if (row["run_id"] != run or load(base / "runs" / f"{run}.json")["status"] != row["status"]
                or path.exists() != (row["status"] == "done")):
            raise ValueError(f"run mismatch {key}")
        yield row, load(path) if path.exists() else None
    if expected:
        raise ValueError(f"incomplete schedule {expected}")


def replay(data, score):
    folders = {s: data / f"scenario_{s}" for s in "123"}
    gold = {s: load(f / "groundtruth.txt") for s, f in folders.items()}
    manifest = load(folders["3"] / "manifest.json")
    orders = main_orders(data / manifest["workorder"])
    series = telemetry((r for name in manifest["iot"] for r in load(data / name)), gold["3"])
    # The sample's one confirmed failure is corrective. This is a fixture check,
    # not a general classifier for work-order descriptions.
    corrective = [k for k, r in orders.items() if r["worktype"] == "CM" and r["failurecode"]]
    if len(orders) != gold["1"] or len(corrective) != gold["2"]:
        raise ValueError("work-order fixture changed")
    alternative = {**gold["3"], **{k: series[k] for k in ("start", "end", "observations")}}
    probes = []
    for name, s, answer, expected in controls(gold["3"]):
        strict, content, errors = compare(answer, gold[s])
        if strict != expected:
            raise ValueError(f"control failed: {name}")
        probes.append(dict(case=name, scenario=s, official=score(s, answer), strict=strict,
                           count_content=content, errors=errors))
    rows = []
    for number, name in enumerate(("aob-pilot", "aob-pilot-r2"), 1):
        for row, trace in scheduled(ROOT / "results" / name):
            s = row["scenario"]
            item = {"round": number, **{k: row[k] for k in
                    ("model", "agent", "scenario", "session", "status", "wall_s", "post_hoc")
                    if k in row}}
            rows.append(item)
            if trace is None:
                continue
            answer = trace["answer"]
            passed = score(s, answer)
            runner = "stirrup-agent" if row["agent"] == "stirrup_no_code" else "direct-llm-agent"
            if (trace["runner"] != runner or not trace["model"].endswith("/" + row["model"] + "-4bit")
                    or passed != row["passed"] or row["answer"] != answer
                    or trace["scenario_id"] != s or trace["run_id"] != row["run_id"]
                    or trace["question"].strip() != (folders[s] / "question.txt").read_text().strip()):
                raise ValueError(f"replay mismatch {item}")
            strict, content, errors = compare(answer, gold[s])
            item.update(official=passed, strict=strict, count_content=content, errors=errors,
                        source_window_match=compare(answer, alternative)[0] if s == "3" else None,
                        **execution(trace, orders))
    return rows, probes, dict(reference=gold["3"], projected=series,
                              official_on_projected=score("3", json.dumps(alternative)))


def comparison(rows):
    """Keep missing answers missing. Include the redacted third round only as reported."""
    records = rows.copy()
    for r in load(ROOT / "paper/aaai27-b2/review-20261221/matched.json"):
        agent, scenario = r["run_id"].rsplit("_", 1)
        records.append(dict(round=3, model="minicpm5-2b", agent=agent, scenario=scenario,
                            status=r["status"], official=r["passed"]))
    key = itemgetter("round", "model", "agent")
    for (number, model, agent), group in groupby(sorted(records, key=key), key):
        batch = list(group)
        observed = [r for r in batch if r["status"] == "done"]
        summary = dict(round=number, model=model, agent=agent, scheduled=len(batch),
                       done=len(observed), timeout=sum(r["status"] == "timeout" for r in batch),
                       error=sum(r["status"] == "error" for r in batch),
                       official=sum(r["official"] for r in observed))
        if number != 3:
            summary.update(strict=sum(r["strict"] for r in observed),
                           count_observed=sum(r["scenario"] != "3" for r in observed),
                           count_content=sum(r["count_content"] is True for r in observed),
                           finish_consistent=sum(r["finish"] == "consistent" for r in observed)
                           if agent == "stirrup_no_code" else None)
        yield summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.checkout.resolve()
    git = ["git", "-C", str(base)]
    revision = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    if revision not in PINS or subprocess.check_output(git + ["status", "--porcelain", "--", "src"]):
        parser.error("use a clean 7f1c092 or b63a5bc checkout")
    sys.path.insert(0, str(base / "src"))
    from evaluation.models import Scenario
    from evaluation.scorers import get

    data = base / "src/couchdb/scenarios_data"
    scorer = get("static_json")
    scenarios = {s: Scenario(id=s, text=(f / "question.txt").read_text(),
                             expected_answer=(f / "groundtruth.txt").read_text())
                 for s in "123" for f in [data / f"scenario_{s}"]}

    def score(s, answer):
        return scorer(scenarios[s], answer, "").passed

    rows, probes, metadata = replay(data, score)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, records in (("runs", rows), ("controls", probes),
                          ("comparison", list(comparison(rows)))):
        with (args.output / f"{name}.csv").open("w", newline="") as stream:
            fields = dict.fromkeys(k for r in records for k in r)
            writer = csv.DictWriter(stream, fieldnames=list(fields), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    (args.output / "reference.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(revision, len(rows), "scheduled,", len(probes), "controls")


if __name__ == "__main__":
    main()
