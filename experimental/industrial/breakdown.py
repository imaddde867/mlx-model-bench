"""Trace breakdowns quoted in RESULTS.md. Exploratory: the fixed analysis is in analysis.py.

    .venv-mlxlm/bin/python -m experimental.industrial.breakdown BATCH
"""
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import agent, study
from .cases import cases

ROOT = Path(__file__).resolve().parents[2] / "results/industrial"
TOOL_ARMS = ("raw", "repaired")
INSPECTIONS = ("inspect", "inspect_order")


def calls(row):
    """(action, succeeded) for each response. The action is None without a usable call."""
    return [(agent.action_of(e), "result" in e and "error" not in e["result"]) for e in row["events"]]


def used(row, *names, succeeded=False):
    return any(a and a["tool"] in names and (ok or not succeeded) for a, ok in calls(row))


def answer(case, row):
    if row["status"] != "finished":
        return None
    return agent.step(case, row["arm"], row["events"][-1], None)[1]


def needs_rule(row):
    """A verified pass whose order and registry evidence came only from the shortcut."""
    return bool(row["verified"]) and not all(used(row, t, succeeded=True) for t in ("orders", "assets"))


def code_as_name(case, row):
    """A maintenance code was passed where a tool needs the registry name."""
    codes = {a["asset_id"] for a in case.assets}
    return any(a and a["tool"] in ("inspect", "history") and a.get("asset") in codes for a, _ in calls(row))


def abstention(case, row):
    given = answer(case, row)
    if row["strict"]:
        return "correct"
    if given is None:
        return row["status"]
    if not isinstance(given, dict) or "abstain" not in given:
        return "named a target"
    return "right reason, extra fields" if given["abstain"] == case.gold["abstain"] else "wrong reason"


def empty_claim(case, row):
    """A finished answer reporting zero observations and zero anomalies."""
    given = answer(case, row)
    return isinstance(given, dict) and given.get("observations") == given.get("n_anomalies") == 0


def abstained_in_text(case, row):
    """The exact abstention was written as message text, which the harness does not accept."""
    return any(a is None and agent.parse(e["text"].strip()) == case.gold
               for (a, _), e in zip(calls(row), row["events"]))


def token_use(rows):
    usage = [e["usage"] for r in rows for e in r["events"]]
    prompt, generated = ([u[k] for u in usage] for k in ("prompt_tokens", "completion_tokens"))
    return {"prompt_range": [min(prompt), max(prompt)], "generated_median": statistics.median(generated),
            "generated_max": max(generated)}


def without_rule(rows):
    """Telemetry repaired minus raw, and its leave-one-case-out range, dropping rule-dependent passes."""
    by_case = defaultdict(list)
    for r in rows:
        by_case[r["case"]].append((r["arm"] == "repaired") - (r["arm"] == "raw")
                                  if r["verified"] and not needs_rule(r) else 0)
    repeats = len(rows) // len(by_case) // len(TOOL_ARMS)
    deltas = [sum(v) / repeats for v in by_case.values()]
    omit = [(sum(deltas) - d) / (len(deltas) - 1) for d in deltas]
    return {"delta": sum(deltas) / len(deltas), "leave_one_case_out_range": [min(omit), max(omit)]}


def breakdown(rows, fixtures):
    out = {"warnings": sum(any(r[w].get("warnings") for w in ("before", "after")) for r in rows),
           "max_swap_gb": max(r[w]["snap"].get("swap_used_gb") or 0 for r in rows for w in ("before", "after")),
           "models": {}}
    for model in sorted({r["model"] for r in rows}):
        def pick(family=None, *arms):
            return [r for r in rows if r["model"] == model and family in (None, r["family"])
                    and (not arms or r["arm"] in arms)]

        abstain = defaultdict(Counter)
        for r in pick("abstain", *TOOL_ARMS):
            case = fixtures[r["case"]]
            row = abstain[f"{r['arm']}, {'identity only' if case.threshold is None else 'threshold'}"]
            row[abstention(case, r)] += 1
            row["inspected some sensor"] += used(r, *INSPECTIONS, succeeded=True)
        reasons = Counter()
        for r in pick("abstain", "direct"):
            given = answer(fixtures[r["case"]], r)
            if isinstance(given, dict) and "abstain" in given:
                reasons[given["abstain"]] += 1
        stable = {}
        for arm in TOOL_ARMS:
            verdicts = defaultdict(set)
            for r in pick(None, arm):
                verdicts[r["case"]].add(r["verified"])
            stable[arm] = [sum(len(v) == 1 for v in verdicts.values()), len(verdicts)]
        as_text = [r for r in pick("abstain", *TOOL_ARMS) if abstained_in_text(fixtures[r["case"]], r)]
        shortcut = [r for r in pick("telemetry", "repaired") if used(r, "inspect_order")]
        finishes = [e["finish_reason"] for r in pick() for e in r["events"]]
        out["models"][model] = {
            "telemetry_shortcut_attempts": {"attempts": len(shortcut),
                                            "verified": sum(r["verified"] for r in shortcut)},
            "telemetry_unverified_empty_claims": {
                arm: sum(not r["verified"] and empty_claim(fixtures[r["case"]], r)
                         for r in pick("telemetry", arm)) for arm in TOOL_ARMS},
            "telemetry_passes_needing_shortcut_rule": sum(map(needs_rule, pick("telemetry", "repaired"))),
            "telemetry_without_shortcut_rule": without_rule(pick("telemetry", *TOOL_ARMS)),
            "telemetry_code_as_name": {
                arm: {"attempts": len(bad), "verified": sum(r["verified"] for r in bad)} for arm in TOOL_ARMS
                for bad in [[r for r in pick("telemetry", arm) if code_as_name(fixtures[r["case"]], r)]]},
            "count_calls": {arm: dict(Counter(a["tool"] if a else "none" for r in pick("count", arm)
                                              for a, _ in calls(r))) for arm in TOOL_ARMS},
            "count_attempts_trying_inspection": {
                arm: sum(used(r, *INSPECTIONS) for r in pick("count", arm)) for arm in TOOL_ARMS},
            "long_successful_routes": {
                arm: dict(Counter("+".join(t for t in ("history", "inspect") if used(r, t, succeeded=True))
                                  or "none" for r in pick("long", arm))) for arm in TOOL_ARMS},
            "long_max_prompt_tokens": max(e["usage"]["prompt_tokens"] for r in pick("long", *TOOL_ARMS)
                                          for e in r["events"]),
            "abstain": {k: dict(v) for k, v in sorted(abstain.items())},
            "abstained_in_text": {"attempts": len(as_text), "outcomes": dict(Counter(
                abstention(fixtures[r["case"]], r) for r in as_text))},
            "direct_abstain_reasons": dict(reasons),
            "cases_with_one_verdict": stable,
            "tokens": {f: {arm: token_use(pick(f, arm)) for arm in agent.ARMS}
                       for f in dict.fromkeys(r["family"] for r in rows)},
            "responses_at_token_cap": [finishes.count("length"), len(finishes)],
        }
    return out


def main(batch):
    folder = ROOT / batch / "study"
    study.report(folder, False)  # replays and regrades every attempt, refusing an incomplete batch
    rows = [study.read(folder / f"{i:04d}" / "result.json")
            for i in range(len(study.read(folder / "manifest.json")["design"]["schedule"]))]
    print(json.dumps(breakdown(rows, {c.id: c for c in cases()}), indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
