"""Public per-attempt evidence for the industrial study, without the private raw records.

    python -m experimental.industrial.dataset export BATCH   # needs the local raw batch
    python -m experimental.industrial.dataset verify         # needs only the committed files

Fields are copied from an allowlist, so a new raw field stays private until it is added here.
"""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from . import agent, analysis, breakdown, study
from .cases import cases

EVIDENCE = Path(__file__).resolve().parent / "evidence"
FILES = ("attempts.jsonl", "fixtures.json", "manifest.json", "summary.json")
SPEC = ("model", "arm", "case", "family", "repeat")
MEASURED = ("status", "elapsed_s", "ready_s", "peak_server_rss_gb")
GRADES = ("strict", "verified", "target", "evidence", "missing", "tool_errors", "turns",
          "shortcut_attempts", "threshold_supplied")
EVENT = ("text", "tool_calls", "nonce", "request_sha256", "finish_reason", "usage", "seconds")
SNAPSHOT = ("swap_used_gb", "mem_free_pct", "power", "low_power_mode", "cpu_speed_limit_pct")
MANIFEST = ("checkpoints", "versions", "python", "os", "chip", "memory", "commit", "condition", "design")


def short(result):
    """History pages are regenerated from the fixtures, so only their digest is stored."""
    if "site_name" not in result:
        return result
    return dict(page_sha256=study.digest(result), returned=result["returned"], next_cursor=result["next_cursor"])


def public(row, origin):
    out = {k: row[k] for k in (*SPEC, *MEASURED)}
    out.update({k: row[k] for k in GRADES if k in row})
    out["start_offset_s"] = (datetime.fromisoformat(row["started"]) - origin).total_seconds()
    for when in ("before", "after"):
        # A warning names the process. Keep only its kind.
        out[when] = dict(snap={k: row[when]["snap"][k] for k in SNAPSHOT},
                         warnings=[w.split(":")[0] for w in row[when]["warnings"]])
    out["events"] = [dict({k: e[k] for k in EVENT}, reasoning_chars=len(e["reasoning"]),
                          **({"result": short(e["result"])} if "result" in e else {})) for e in row["events"]]
    out["raw_sha256"] = study.digest(row)
    return out


def regrade(row, spec, case, checkpoint):
    """Replay requests, tools and grade from the public record. Return the row with full tool results."""
    if any(row[k] != v for k, v in spec.items()):
        raise ValueError("attempt differs from the schedule")
    messages, events = agent.prompt(case, row["arm"]), []
    with TemporaryDirectory() as work:
        for i, stored in enumerate(row["events"]):
            body = study.body(messages, checkpoint["template"], agent.MAX_TOKENS, stored["nonce"],
                              agent.tools(case, row["arm"]))
            if stored["request_sha256"] != study.digest(body):
                raise ValueError("request does not replay")
            event = {k: v for k, v in stored.items() if k != "result"}
            status, value = agent.step(case, row["arm"], event, Path(work) / str(i))
            if (status == "continue") != ("result" in stored):
                raise ValueError("tool result missing or unexpected")
            if status == "continue":
                if short(value) != stored["result"]:
                    raise ValueError("tool result does not replay")
                event["result"] = value
                agent.append_result(messages, event)
            events.append(event)
    grade = study.score(case, row["arm"], row["status"], events)
    if any(row[k] != v for k, v in grade.items()):
        raise ValueError("grade does not replay")
    return dict(row, events=events)


def summary(rows):
    result = dict(analysis=analysis.summarize(rows),
                  breakdown=breakdown.breakdown(rows, {c.id: c for c in cases()}))
    return json.loads(json.dumps(result))


def replay(folder):
    """Recompute every published statistic from the public rows."""
    manifest = study.read(folder / "manifest.json")
    fixtures = {c.id: c for c in cases()}
    if manifest["design"] != study.design(False) or study.digest(
            study.read(folder / "fixtures.json")) != manifest["design"]["fixtures"]:
        raise ValueError("design changed")
    rows = [json.loads(line) for line in (folder / "attempts.jsonl").read_text().splitlines()]
    return summary([regrade(row, spec, fixtures[spec["case"]], manifest["checkpoints"][spec["model"]])
                    for row, spec in zip(rows, manifest["design"]["schedule"], strict=True)])


def sums(folder):
    return "".join(f"{hashlib.sha256((folder / f).read_bytes()).hexdigest()}  {f}\n" for f in FILES)


def export(raw, folder):
    study.report(raw, False)  # refuses an incomplete or altered batch
    manifest = study.read(raw / "manifest.json")
    rows = [study.read(raw / f"{i:04d}" / "result.json") for i in range(len(manifest["design"]["schedule"]))]
    origin = datetime.fromisoformat(rows[0]["started"])
    folder.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(public(r, origin), sort_keys=True) for r in rows]
    (folder / "attempts.jsonl").write_text("\n".join(lines) + "\n")
    for name, value in (("fixtures.json", study.read(raw / "fixtures.json")),
                        ("manifest.json", {k: manifest[k] for k in MANIFEST})):
        (folder / name).write_text(json.dumps(value, sort_keys=True) + "\n")
    (folder / "summary.json").write_text(json.dumps(replay(folder), indent=1, sort_keys=True) + "\n")
    (folder / "SHA256SUMS").write_text(sums(folder))


def verify(folder=EVIDENCE):
    if (folder / "SHA256SUMS").read_text() != sums(folder):
        raise ValueError("checksum mismatch")
    if replay(folder) != study.read(folder / "summary.json"):
        raise ValueError("summary does not replay")


if __name__ == "__main__":
    if sys.argv[1:2] == ["export"] and len(sys.argv) == 3:
        export(study.ROOT / "results/industrial" / sys.argv[2] / "study", EVIDENCE)
    elif sys.argv[1:] != ["verify"]:
        sys.exit(__doc__)
    verify()
    print("504 attempts replay; checksums and statistics match")
