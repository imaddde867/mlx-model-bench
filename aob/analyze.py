#!/usr/bin/env python3
"""Summarize the AssetOpsBench pilot against the pre-registered rules.

Reads, per model and session, results/aob-pilot/<model>/<session>/:
  runs/<run_id>.json           driver record (status, wall time, snapshots)
  trajectories/<run_id>.json   AOB trajectory (tool calls and outputs)
  reports/_aggregate.json      AOB static_json evaluation (passed per run)
Post-hoc 404 evidence comes from the committed server_dead_evidence.json, built
once from the git-ignored logs/ with --extract-evidence.
Writes summary.json, summary.md and, once, a blinded correction-effort sheet
(ratings_blind.csv + ratings_key.json). Fill the `effort` column (0-3, see
aob/PROTOCOL.md) and rerun to include the ratings. Stdlib only.
"""

import csv
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "aob" / "pilot.json").read_text())
TOOL_AGENT = "stirrup_no_code"
SKIP_DIRS = {"logs", "smoke"}
SERVER_DEAD = "not_measured_server_dead"  # post hoc, after round 2 (aob/PROTOCOL.md)
DEAD_WITHIN_S = 10
EVIDENCE = "server_dead_evidence.json"
ACCESS_404 = re.compile(r'\[(\d{2}/\w{3}/\d{4} \d{2}:\d{2}:\d{2})\] "POST [^"]*" 404')


def load(path):
    return json.loads(Path(path).read_text())


def is_error(output):
    """A tool result counts as an error when the server says so, or is empty."""
    if output is None:
        return True
    if isinstance(output, dict):
        return bool(output.get("error")) or output.get("isError") is True
    text = str(output).strip()
    if not text:
        return True
    head = text[:200].lower()
    if head.startswith("error") or '"error"' in head or "'error'" in head:
        return True
    try:
        doc = json.loads(text)
    except ValueError:
        return False
    return isinstance(doc, dict) and bool(doc.get("error"))


def tool_calls(traj):
    turns = ((traj or {}).get("trajectory") or {}).get("turns") or []
    return [tc for t in turns for tc in (t.get("tool_calls") or [])]


def servers_ok(calls):
    ok = set()
    for tc in calls:
        name = tc.get("name") or ""
        if "__" in name and not is_error(tc.get("output")):
            ok.add(name.split("__", 1)[0])
    return ok


def passed_by_run(report_path):
    if not report_path.exists():
        return {}
    rep = load(report_path)
    return {r.get("run_id"): bool((r.get("score") or {}).get("passed"))
            for r in rep.get("results", [])}


def collect(out):
    rows = []
    ev = load(out / EVIDENCE) if (out / EVIDENCE).exists() else {}
    for model_dir in sorted(p for p in out.iterdir() if p.is_dir() and p.name not in SKIP_DIRS):
        for sess in sorted(p for p in model_dir.iterdir() if p.is_dir()):
            passed = passed_by_run(sess / "reports" / "_aggregate.json")
            for rec_path in sorted((sess / "runs").glob("*.json")):
                rec = load(rec_path)
                traj_path = sess / "trajectories" / f"{rec['run_id']}.json"
                traj = load(traj_path) if traj_path.exists() else None
                calls = tool_calls(traj)
                req = set(CONFIG["required_servers"][rec["scenario"]])
                ok = servers_ok(calls)
                warn = sorted(set((rec.get("before") or {}).get("warnings") or [])
                              | set((rec.get("after") or {}).get("warnings") or []))
                is_tool = rec["agent"] == TOOL_AGENT
                rows.append({
                    "model": model_dir.name, "session": sess.name, "agent": rec["agent"],
                    "scenario": rec["scenario"], "run_id": rec["run_id"], "status": rec.get("status"),
                    "wall_s": rec.get("wall_s"), "started": rec.get("started"),
                    "log_404": "Error code: 404" in ((ev.get(f"{model_dir.name}/{sess.name}/{rec['run_id']}")
                                                     or {}).get("client_line") or ""),
                    # a run with no evaluated trajectory did not pass
                    "passed": passed.get(rec["run_id"], False),
                    "answer": (traj or {}).get("answer"), "trajectory": traj is not None,
                    "tool_calls": len(calls),
                    "servers_ok": sorted(ok), "required": sorted(req),
                    "tools_executed": (req <= ok) if is_tool else None,
                    "warnings": warn,
                })
    label_server_dead(rows)
    return rows


def extract_evidence(out):
    """Per run that did not finish (error or timeout): the client's 404 line (client logs carry no timestamps) and the
    server access-log 404 lines inside the run's started..ended window (server local
    time, converted to UTC with this machine's zone). Reads the git-ignored logs/."""
    logs, ev = out / "logs", {}
    for rec_path in sorted(out.glob("*/*/runs/*.json")):
        rec = load(rec_path)
        if rec.get("status") == "done":
            continue
        model, sess = rec_path.parts[-4], rec_path.parts[-3]
        client = logs / f"{model}-{sess}-{rec['run_id']}.txt"
        line = next((l.strip() for l in client.read_text(errors="replace").splitlines()
                     if "Error code: 404" in l), None) if client.exists() else None
        lo = datetime.fromisoformat(rec["started"])
        hi = datetime.fromisoformat(rec["ended"])
        hits = []
        server = logs / f"{model}-{sess}-{rec['run_id']}-server.txt"  # --server-per-run (round 3)
        if not server.exists():
            server = logs / f"{model}-{sess}-server.txt"  # one server per session (rounds 1, 2)
        for l in (server.read_text(errors="replace").splitlines() if server.exists() else []):
            m = ACCESS_404.search(l)
            if m:
                at = datetime.strptime(m.group(1), "%d/%b/%Y %H:%M:%S").astimezone().astimezone(timezone.utc)
                if lo <= at <= hi:  # 1 s resolution: a boundary hit can be a neighbour's
                    hits.append({"line": l.strip(), "at_utc": at.isoformat()})
        ev[f"{model}/{sess}/{rec['run_id']}"] = {
            "client_log": f"logs/{client.name}", "client_line": line,
            "server_log": f"logs/{server.name}", "server_404": hits,
            "started": rec["started"], "ended": rec["ended"], "wall_s": rec.get("wall_s")}
    (out / EVIDENCE).write_text(json.dumps(ev, indent=2, sort_keys=True) + "\n")
    return ev


def label_server_dead(rows):
    """Post hoc: an error within DEAD_WITHIN_S with a 404, after a timeout in the same
    model session, was not measured (the server died); pre-registered verdicts ignore it."""
    for key in {(r["model"], r["session"]) for r in rows}:
        timed_out = False
        for r in sorted((r for r in rows if (r["model"], r["session"]) == key),
                        key=lambda r: r["started"] or ""):
            r["post_hoc"] = None
            if (timed_out and r["status"] == "error" and r["log_404"]
                    and (r["wall_s"] or 0) <= DEAD_WITHIN_S):
                r["post_hoc"] = SERVER_DEAD
            timed_out = timed_out or r["status"] == "timeout"


def verdicts(rows):
    out = {}
    for model in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == model]
        tool = [r for r in mine if r["agent"] == TOOL_AGENT]
        sessions = sorted({r["session"] for r in mine})
        device = bool(tool) and all(r["status"] == "done" and r["tool_calls"] > 0 for r in tool)
        stability = {}
        for agent in sorted({r["agent"] for r in mine}):
            for sid in sorted({r["scenario"] for r in mine}):
                vals = [r["passed"] for r in sorted(mine, key=lambda x: x["session"])
                        if r["agent"] == agent and r["scenario"] == sid]
                stability[f"{agent}/{sid}"] = {
                    "passed": vals, "stable": len(set(vals)) == 1 and len(vals) == len(sessions)}
        unsupported = []
        for r in tool:
            if not r["passed"]:
                continue
            base = [b for b in mine if b["agent"] != TOOL_AGENT and b["session"] == r["session"]
                    and b["scenario"] == r["scenario"]]
            why = []
            if not r["tools_executed"]:
                why.append("required tools not executed")
            if any(b["passed"] for b in base):
                why.append("no-tool baseline also passed")
            if why:
                unsupported.append({"run": f"{r['session']}/{r['run_id']}", "why": why})
        out[model] = {
            "sessions": sessions,
            "runs": len(mine),
            "device_rung_agent": device,
            "stability": stability,
            "unsupported_scores": unsupported,
            "tool_agent_passes": sum(1 for r in tool if r["passed"]),
            "tool_agent_runs": len(tool),
            "tool_agent_executed": sum(1 for r in tool if r["tools_executed"]),
            "baseline_passes": sum(1 for r in mine if r["agent"] != TOOL_AGENT and r["passed"]),
            "baseline_runs": len(mine) - len(tool),
            "timeouts_or_errors": sum(1 for r in mine if r["status"] != "done"),
            "runs_with_warnings": sum(1 for r in mine if r["warnings"]),
            "post_hoc": {
                SERVER_DEAD: [f"{r['session']}/{r['run_id']}" for r in mine
                              if r.get("post_hoc") == SERVER_DEAD],
                "tool_agent_runs_measured": sum(1 for r in tool if r.get("post_hoc") != SERVER_DEAD),
                "baseline_runs_measured": sum(1 for r in mine if r["agent"] != TOOL_AGENT
                                              and r.get("post_hoc") != SERVER_DEAD),
            },
        }
    return out


def sheet_seed(out):
    # per-round seed: rounds share row order, so one seed would give identical keys
    return 20261204 if out.name == "aob-pilot" else f"20261204-{out.name}"


def rating_sheet(rows, out, seed=None):
    sheet, key = out / "ratings_blind.csv", out / "ratings_key.json"
    if seed is None:
        seed = sheet_seed(out)
    tool = [r for r in rows if r["agent"] == TOOL_AGENT]
    if sheet.exists() or not tool:
        return
    order = list(range(len(tool)))
    random.Random(seed).shuffle(order)
    mapping = {}
    with open(sheet, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "scenario", "answer", "tool_calls", "servers_ok", "effort", "note"])
        for n, i in enumerate(order, 1):
            r = tool[i]
            item = f"item{n:02d}"
            mapping[item] = f"{r['model']}/{r['session']}/{r['run_id']}"
            w.writerow([item, r["scenario"], (r["answer"] or "")[:400], r["tool_calls"],
                        " ".join(r["servers_ok"]), "", ""])
    key.write_text(json.dumps(mapping, indent=2) + "\n")


def ratings(out):
    sheet, key = out / "ratings_blind.csv", out / "ratings_key.json"
    if not (sheet.exists() and key.exists()):
        return {}
    mapping = None
    got = {}
    with open(sheet) as fh:
        for row in csv.DictReader(fh):
            if (row.get("effort") or "").strip() in ("0", "1", "2", "3"):
                if mapping is None:
                    mapping = load(key)
                got[mapping[row["item"]]] = int(row["effort"])
    return got


def effort_summary(rows, rated):
    """Per model: effort counts over completed runs (trajectory recorded) and,
    separately, over incomplete runs (aob/PROTOCOL.md, 2026-12-05)."""
    done = {f"{r['model']}/{r['session']}/{r['run_id']}": r["trajectory"] for r in rows}
    out = {}
    for k, e in rated.items():
        part = out.setdefault(k.split("/")[0], {"completed": [0] * 4, "incomplete": [0] * 4})
        part["completed" if done[k] else "incomplete"][e] += 1
    return out


def markdown(rows, v, rated):
    sessions = sorted({r["session"] for r in rows})
    lines = ["# AssetOpsBench pilot summary", "",
             ("Generated by `aob/analyze.py` from the run records. Pass = AOB static_json "
              "`passed`. Tools = every required MCP server returned a non-error result "
              "(tool agent only)."), "",
             "| Model | Agent | Scenario | " + " | ".join(f"{s} pass" for s in sessions)
             + " | " + " | ".join(f"{s} tools" for s in sessions) + " |",
             "|---|---|---|" + "---|" * (2 * len(sessions))]
    fmt = {True: "yes", False: "no", None: "-"}
    for model in sorted({r["model"] for r in rows}):
        for agent in sorted({r["agent"] for r in rows}):
            for sid in sorted({r["scenario"] for r in rows}):
                cell = {r["session"]: r for r in rows
                        if r["model"] == model and r["agent"] == agent and r["scenario"] == sid}
                if not cell:
                    continue
                p = [fmt[cell[s]["passed"]] if s in cell else "missing" for s in sessions]
                t = [fmt[cell[s]["tools_executed"]] if s in cell else "missing" for s in sessions]
                lines.append(f"| {model} | {agent} | {sid} | " + " | ".join(p)
                             + " | " + " | ".join(t) + " |")
    lines += ["", "## Verdicts", ""]
    for model, d in v.items():
        unstable = sum(1 for c in d["stability"].values() if not c["stable"])
        lines.append(
            f"- **{model}**: device rung (agent) {'met' if d['device_rung_agent'] else 'not met'}; "
            f"tool agent passed {d['tool_agent_passes']}/{d['tool_agent_runs']} "
            f"(required tools executed in {d['tool_agent_executed']}/{d['tool_agent_runs']}); "
            f"no-tool baseline passed {d['baseline_passes']}/{d['baseline_runs']}; "
            f"unstable cells {unstable}/{len(d['stability'])}; "
            f"unsupported scores {len(d['unsupported_scores'])}; "
            f"timeouts or errors {d['timeouts_or_errors']}; "
            f"runs with condition warnings {d['runs_with_warnings']}/{d['runs']}.")
        for u in d["unsupported_scores"]:
            lines.append(f"  - unsupported: {u['run']} ({'; '.join(u['why'])})")
        dead = d["post_hoc"][SERVER_DEAD]
        if dead:
            ph = d["post_hoc"]
            lines.append(
                f"  - *Post hoc, not pre-registered:* {len(dead)} of the "
                f"{d['timeouts_or_errors']} timeouts or errors are `{SERVER_DEAD}` "
                f"(error with a 404 within {DEAD_WITHIN_S} s, after a timed-out run in the "
                f"same session); measured runs: tool agent "
                f"{d['tool_agent_passes']}/{ph['tool_agent_runs_measured']}, baseline "
                f"{d['baseline_passes']}/{ph['baseline_runs_measured']}. "
                f"Runs: {', '.join(dead)}.")
    if rated:
        lines += ["", "## Correction effort (blinded, one rater)", ""]
        for model, part in sorted(effort_summary(rows, rated).items()):
            for name, c in part.items():
                lines.append(f"- {model}, {name} runs: n={sum(c)}, "
                             + ", ".join(f"{e}: {c[e]}" for e in range(4)))
    return "\n".join(lines) + "\n"


def main(out=None):
    out = Path(out) if out else ROOT / CONFIG["out"]
    rows = collect(out)
    if not rows:
        sys.exit(f"no run records under {out}")
    v = verdicts(rows)
    rating_sheet(rows, out)
    rated = ratings(out)
    (out / "summary.json").write_text(json.dumps(
        {"rows": rows, "verdicts": v, "effort": rated,
         "effort_summary": effort_summary(rows, rated)}, indent=2, sort_keys=True) + "\n")
    (out / "summary.md").write_text(markdown(rows, v, rated))
    print((out / "summary.md").read_text())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--extract-evidence"]
    if "--extract-evidence" in sys.argv:
        extract_evidence(Path(args[0]) if args else ROOT / CONFIG["out"])
    main(args[0] if args else None)
