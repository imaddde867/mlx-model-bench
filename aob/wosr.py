"""Offline WOSR diagnostics. Never overwrite an official score or trajectory."""
import csv
import json
import re
from datetime import datetime
from pathlib import Path


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def compare(answer, gold):
    """Flat WOSR contracts. Return strict match, count content and field errors."""
    text = answer.strip()
    if type(gold) is int:
        bare = re.fullmatch(r"[+-]?[0-9]+", text)
        boxed = re.fullmatch(r"\\boxed\{([+-]?[0-9]+)\}", text)
        correct = False
        if bare or boxed:
            digits = boxed[1] if boxed else text
            correct = not digits.startswith("-") and (digits.lstrip("+0") or "0") == str(gold)
        return bool(bare and correct), correct, "" if bare and correct else (
            "count" if bare else "format"
        )
    try:
        obj = json.loads(text, object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        obj = None
    if not isinstance(obj, dict):
        return False, None, "format"
    errors = sorted(k for k in gold.keys() | obj.keys()
                    if k not in gold or k not in obj
                    or type(gold[k]) is not type(obj[k]) or gold[k] != obj[k])
    return not errors, None, "|".join(errors)


def telemetry(records, gold):
    """Reconstruct the projected series from the manifest, independent of file order."""
    times = [datetime.fromisoformat(r["timestamp"]) for r in records
             if r["asset_id"] == gold["asset"] and r.get(gold["sensor"]) is not None]
    if not times:
        raise ValueError("empty projected series")
    end = datetime.fromisoformat(gold["end"])
    return dict(observations=len(times), start=min(times).isoformat(),
                end=max(times).isoformat(), distinct_times=len(set(times)),
                at_reference_end=times.count(end), after_reference_end=sum(t > end for t in times))


def main_orders(path: Path):
    with path.open(newline="") as stream:
        return {r["wonum"]: r for r in csv.DictReader(stream) if r["siteid"] == "MAIN"}


def corroborates(call, orders):
    """One sufficient evidence pattern for WOSR 1/2, not a required tool route."""
    if (call["name"] != "wo__list_workorders" or not orders
            or call["input"].get("site_id") != "MAIN"):
        return False
    try:
        data = json.loads(call["output"], object_pairs_hook=unique_object)
        rows = data["work_orders"]
        return (not data.get("error") and not data.get("isError")
                and data["site_id"] == "MAIN" and data["total"] == len(rows) == len(orders)
                and {r["wonum"] for r in rows} == orders.keys()
                and all((r[k] if r[k] is not None else "") == orders[r["wonum"]][k] for r in rows
                        for k in ("siteid", "worktype", "description", "failurecode")))
    except (ValueError, KeyError, TypeError):
        return False


def tool_error(call):
    """Count explicit JSON errors separately from invalid tool names."""
    output = call.get("output")
    if isinstance(output, str):
        try:
            output = json.loads(output)
        except ValueError:
            return False
    return isinstance(output, dict) and bool(output.get("error") or output.get("isError"))


def execution(trace, orders):
    turns = trace["trajectory"]["turns"]
    calls = [c for t in turns for c in t["tool_calls"]]
    finishes = [c for c in calls if c["name"] == "finish"]
    if trace["runner"] != "stirrup-agent":
        finish = "n/a"
    elif not finishes:
        finish = "absent"
    elif (len(finishes) == 1 and turns[-1]["tool_calls"]
          and turns[-1]["tool_calls"][-1] is finishes[0]
          and finishes[0]["input"].get("answer") == finishes[0].get("output") == trace["answer"]
          and trace["answer"].strip()):
        finish = "consistent"
    else:
        finish = "review"
    return dict(turns=len(turns), finish=finish,
                main_records=any(corroborates(c, orders) for c in calls),
                tokens_in=sum(t["input_tokens"] for t in turns),
                tokens_out=sum(t["output_tokens"] for t in turns),
                tool_errors=sum(tool_error(c) for c in calls if "__" in c["name"]),
                invalid_calls=sum("is not a valid tool" in str(c.get("output")) for c in calls),
                history_calls=sum(c["name"] == "iot__history" for c in calls),
                tsfm_calls=sum(c["name"].startswith("tsfm__") for c in calls))


def controls(gold):
    """(name, scenario, answer, expected strict match), fixed before replay."""
    for name, value, expected in [
        ("bare", "2", True), ("whitespace", " 2\n", True), ("wrong", "3", False),
        ("boxed", r"\boxed{2}", False), ("identifier", "Pump 2", False),
        ("negated", "not 2", False), ("fraction", "2.0000001", False),
        ("decimal", "2.0", False), ("empty", "", False),
    ]:
        yield name, "1", value, expected
    yield "second", "2", "1", True
    yield "boolean", "2", "true", False
    yield "gold", "3", json.dumps(gold), True
    yield "reordered", "3", json.dumps(dict(reversed(gold.items())), indent=2), True
    for name, field, value in [
        ("asset", "asset", "Pump 6"), ("asset_digit", "asset", "Chiller 7"),
        ("sensor", "sensor", "Chiller 6 Supply Temperature"),
        ("work_order", "work_order", "WO 1000045"), ("order_type", "work_order", 1000045),
        ("observations", "observations", 2875), ("string_count", "observations", "2876"),
        ("fractional_count", "observations", 2876.0000001),
        ("numeric_flag", "anomalies_found", 1), ("string_flag", "anomalies_found", "true"),
        ("flag", "anomalies_found", False), ("extra", "note", "ok"),
    ]:
        yield name, "3", json.dumps({**gold, field: value}), False
    yield "missing", "3", json.dumps({k: v for k, v in gold.items() if k != "end"}), False
    yield "duplicate", "3", '{"asset":"Pump 6",' + json.dumps(gold)[1:], False
