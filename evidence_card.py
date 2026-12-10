#!/usr/bin/env python3
"""Evidence card: which rungs of the claim-evidence ladder a checkpoint's records support.

Reads only committed evidence; loads no model and needs no weights on disk.

  python3 evidence_card.py --model minicpm5-2b --checkpoint mlx-4bit
  python3 evidence_card.py --all            # every registry checkpoint

Rungs are cumulative: a rung counts as met only if every rung below it is met.
"Not met" is a statement about the recorded evidence, not about the model.
"""

import argparse
import json
from pathlib import Path

import gates
import registry

ROOT = Path(__file__).resolve().parent
RUNGS = (
    "Results trace to an exact checkpoint",
    "The model runs on the device",
    "Speed and memory on the device",
    "Task accuracy",
    "Assistant quality",
    "Agent reliability",
    "Deployment for a stated task",
)
MIN_SESSIONS = 5


def _load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def identity(cfg, ckpt, results):
    prov = _load(results / cfg.id / "p0" / f"{ckpt.tag}-provenance.json")
    if prov is None:
        return "not met", "no provenance record", None
    files = prov.get("files") or []
    ok = (prov.get("hf_repo") == ckpt.hf_repo and prov.get("revision") and prov.get("verified") is True
          and files and all(f.get("expected_sha256") and f.get("local_sha256") == f["expected_sha256"]
                            for f in files))
    if not ok:
        return "not met", "provenance incomplete or sha256 mismatch", None
    return "met", f"{len(files)} weight file(s) sha256-matched at revision {prov['revision'][:8]}", prov


def runs(cfg, ckpt, results, prov):
    row = _load(results / cfg.id / "p0" / f"{ckpt.tag}.json")
    if row is None:
        return "not met", "no P0 row"
    checks = {
        "load": row.get("ok") is True,
        "sanity": row.get("sanity") is True,
        "deterministic": row.get("deterministic") is True,
        "current provenance": prov is not None and row.get("weights_fingerprint") == gates.fingerprint(prov),
        "template controls": row.get("template_kwargs") == cfg.template_kwargs,
    }
    failed = [k for k, v in checks.items() if not v]
    return ("not met", "P0 failed: " + ", ".join(failed)) if failed else ("met", "P0 passed: " + ", ".join(checks))


def speed(cfg, ckpt, results):
    """Judge each replicated study on its own; sessions from different studies never pool."""
    best = (0, 0, None)  # (sessions, flagged, study name)
    for study in sorted((results / "replicated").glob("*/REPLICATED_STUDY.md")):
        sessions, flagged = 0, 0
        for s in study.parent.glob("sessions/*/session.json"):
            rec = _load(s)
            if not rec or rec.get("model_id") != cfg.id or rec.get("status") != "completed":
                continue
            if not any(s.parent.glob(f"raw/{cfg.id}/{ckpt.tag}-*")):
                continue
            sessions += 1
            flagged += bool((rec.get("observed") or {}).get("caveats"))
        # Prefer a study with enough sessions, then fewer flagged ones.
        if (sessions >= MIN_SESSIONS, -flagged, sessions) > (best[0] >= MIN_SESSIONS, -best[1], best[0]):
            best = (sessions, flagged, study.parent.name)
    sessions, flagged, name = best
    if sessions < MIN_SESSIONS:
        return "not met", f"{sessions} replicated session(s) in one study; {MIN_SESSIONS} required"
    if flagged:
        return "partly met", f"{name}: {sessions} sessions, {flagged} with recorded condition warnings"
    return "met", f"{name}: {sessions} sessions, none with condition warnings"


def accuracy(cfg, ckpt, results):
    if any((results / cfg.id / "p3").glob("*")):
        return "not met", "exploratory P3 set only; no held-out, task-representative set recorded"
    return "not met", "no accuracy evidence"


def quality(cfg, ckpt, results):
    key = f"{cfg.id}/{ckpt.tag}"
    for path in sorted(results.glob("blind-*/summary.json")):
        s = _load(path) or {}
        if key in (s.get("summary") or {}):
            raters = s.get("raters", 0)
            if raters >= 2 and s.get("status") != "exploratory":
                return "met", f"{path.parent.name}: {raters} raters"
            return "not met", f"{path.parent.name}: {raters} rater(s), status {s.get('status')}"
    return "not met", "not in any blind round"


def agent(cfg, ckpt, results):
    # AOB pilot: primary round per aob/PROTOCOL.md; its rule keeps this rung "not met"
    pilot = json.loads((ROOT / "aob" / "pilot.json").read_text())
    if {"id": cfg.id, "checkpoint": ckpt.tag} in pilot["models"]:
        v = ((_load(results / "aob-pilot-r2" / "summary.json") or {}).get("verdicts") or {}).get(cfg.id)
        if v:
            return "not met", (
                f"aob-pilot-r2: 3 scenarios, tool agent {v['tool_agent_passes']}/{v['tool_agent_runs']}"
                f" (tools executed {v['tool_agent_executed']}), no-tool baseline "
                f"{v['baseline_passes']}/{v['baseline_runs']}; counts, not a rate")
    for path in sorted(results.glob(f"p4-*/{cfg.id}/p4/{ckpt.tag}-results.json")):
        s = _load(path) or {}
        if s.get("status") == "validated":
            return "met", f"{path.parts[-4]}: validated"
        return "not met", f"{path.parts[-4]}: status {s.get('status')}"
    return "not met", "no agent evaluation recorded"


def card(cfg, ckpt, results=ROOT / "results"):
    results = Path(results)
    r1, why1, prov = identity(cfg, ckpt, results)
    rows = [(r1, why1), runs(cfg, ckpt, results, prov), speed(cfg, ckpt, results),
            accuracy(cfg, ckpt, results), quality(cfg, ckpt, results), agent(cfg, ckpt, results),
            ("not met", "requires every rung above at the task's context and load")]
    out, blocked = [], False
    for rung, (status, why) in zip(RUNGS, rows):
        if blocked and status != "not met":
            why = f"{why} (lower rung not met)"
            status = "not met"
        out.append((rung, status, why))
        blocked = blocked or status != "met"
    return out


def render(cfg, ckpt, rows):
    lines = [f"### {cfg.name} / {ckpt.tag} ({ckpt.publisher}, {ckpt.bits_per_weight:.2f} bpw)", "",
             "| Rung | Status | Evidence |", "|---|---|---|"]
    lines += [f"| {rung} | {status} | {why} |" for rung, status, why in rows]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model")
    ap.add_argument("--checkpoint")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--results", default=str(ROOT / "results"))
    args = ap.parse_args(argv)
    if args.all:
        pairs = [(m, c) for m in registry.list_models() for c in m.checkpoints.values()]
    elif args.model:
        cfg = registry.get_model(args.model)
        pairs = [(cfg, cfg.checkpoint(args.checkpoint))]
    else:
        ap.error("pass --model (and optionally --checkpoint) or --all")
    print("\n\n".join(render(m, c, card(m, c, args.results)) for m, c in pairs))


if __name__ == "__main__":
    main()
