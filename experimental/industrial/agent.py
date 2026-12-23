"""Bounded JSON agent and independent transcript replay for the industrial extension."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from aob.wosr import compare, unique_object
from . import pipeline

ARMS = ("direct", "raw", "repaired")
MAX_TURNS = 8
PAGE = 1000  # upstream iot.history maximum
MAX_TOKENS = 2048  # includes reasoning, which LFM2.5 always emits before its answer
SECONDS = 300
BASE = """You are a maintenance analyst. Ignore the request ID. Return one JSON value only.
Use exact case-sensitive names. Match orders to assets by site and asset_id.
The exact sensor name is the asset name, a space, then the order measurement."""
ACTIONS = """
Return ONE action per message. Available JSON actions:
{"tool":"orders"} lists work orders.
{"tool":"assets"} lists the asset registry and installed sensors."""
HISTORY = """
{"tool":"history","site":"...","asset":"...","sensor":"..."} returns up to 1000 history rows. While has_more is true, repeat with "cursor" set to next_cursor."""
INSPECT = """
{"tool":"inspect","site":"...","asset":"...","sensor":"..."} checks a registered sensor at the question threshold."""
SHORTCUT = """
{"tool":"inspect_order","work_order":"..."} resolves the order to a registered sensor and performs the same inspection."""
END = """
To submit, use {"tool":"finish","answer":VALUE} with VALUE the requested JSON value, not quoted JSON.
Before submitting, read orders. Also read assets for any named order. For a requested
threshold analysis, @GOAL if present. If the order cannot
be resolved to an installed sensor, follow the question’s abstention instruction.
@ACCESS available only when the question specifies a threshold.
You have eight actions including finish. Tool errors consume one action."""


def prompt(case, arm):
    if arm not in ARMS:
        raise ValueError(arm)
    if arm == "direct":
        instructions = BASE + "\nAnswer the question directly."
    elif case.family == "long":
        instructions = (BASE + ACTIONS + HISTORY + (INSPECT if arm == "repaired" else "")
                        + END.replace("@GOAL", "check the complete history of the requested sensor")
                        .replace("@ACCESS", "History is"))
    else:
        instructions = (BASE + ACTIONS + INSPECT + (SHORTCUT if arm == "repaired" else "")
                        + END.replace("@GOAL", "inspect the requested sensor")
                        .replace("@ACCESS", "Inspection is"))
    return [{"role": "user", "content": instructions + "\nQuestion:\n" + case.question}]


def reject(value):
    raise ValueError(value)


def parse(text):
    try:
        parsed = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject)
        json.dumps(parsed, allow_nan=False, ensure_ascii=False).encode()
        return parsed
    except (ValueError, RecursionError):
        return None


def resolve(case, number):
    """Resolve only against the public fixture. Never consult the expected answer."""
    orders = [r for r in case.orders if r["work_order"] == number]
    if len(orders) != 1:
        return None
    order = orders[0]
    matches = [r for r in case.assets if r["site"] == order["site"]
               and r["asset_id"] == order["asset_id"]]
    if len(matches) != 1:
        return None
    asset = matches[0]
    sensor = asset["asset"] + " " + order["measurement"]
    if asset["sensors"].count(sensor) != 1:
        return None
    return dict(site=asset["site"], asset=asset["asset"], sensor=sensor)


def inspect(case, target, directory):
    history = pipeline.history_adapter(case.history, **target,
                                       page_size=PAGE if case.family == "long" else 4)
    digest = pipeline.source_digest(case.history, **target)
    series = pipeline.materialize(history, **target, directory=directory, expected_digest=digest)
    result = pipeline.detect(series, threshold=case.threshold)
    return {**target, **{k: series[k] for k in ("observations", "start", "end", "sha256", "pages")},
            **{k: result[k] for k in ("n_anomalies", "labels_sha256")}}


def page(case, target, cursor):
    """One upstream-shaped history page, returned to the model instead of to a file."""
    try:
        return pipeline.history_adapter(case.history, **target, page_size=PAGE)(
            site_name=target["site"], asset_id=target["asset"], sensors=[target["sensor"]], cursor=cursor)
    except ValueError:
        return {"error": "unknown cursor"}


def dispatch(case, arm, action, directory):
    if arm not in ("raw", "repaired") or not isinstance(action, dict) or not all(type(v) is str for v in action.values()):
        return {"error": "invalid action"}
    if action == {"tool": "orders"}:
        return {"orders": case.orders}
    if action == {"tool": "assets"}:
        return {"assets": case.assets}
    if case.threshold is None:
        return {"error": "unsupported action"}
    target = None
    long = case.family == "long"
    paging = long and action.get("tool") == "history"
    named = paging or (action.get("tool") == "inspect" and (not long or arm == "repaired"))
    if named and action.keys() - ({"cursor"} if paging else set()) == {"tool", "site", "asset", "sensor"}:
        candidate = {k: action[k] for k in ("site", "asset", "sensor")}
        if any((r["site"], r["asset"]) == (candidate["site"], candidate["asset"])
               and candidate["sensor"] in r["sensors"] for r in case.assets):
            target = candidate
    if (arm == "repaired" and not long and action.get("tool") == "inspect_order"
            and action.keys() == {"tool", "work_order"}):
        target = resolve(case, action["work_order"])
    if not target:
        return {"error": "invalid action or unresolved registry entry"}
    if not any(r["asset_id"] == target["asset"] and r.get(target["sensor"]) is not None
               for r in case.history):
        return {"error": "no observations"}
    if paging:
        return page(case, target, action.get("cursor"))
    return inspect(case, target, directory)


def step(case, arm, text, directory):
    action = parse(text)
    if arm == "direct":
        return ("finished" if action is not None else "invalid"), action
    if (isinstance(action, dict) and action.get("tool") == "finish"
            and action.keys() == {"tool", "answer"}):
        return "finished", action["answer"]
    return "continue", dispatch(case, arm, action, directory)


def append_result(messages, event):
    messages.extend([{"role": "assistant", "content": event["text"]},
                     {"role": "user", "content": "Tool result\n" + json.dumps(event["result"], sort_keys=True)}])


def run(case, arm, request, directory, events):
    messages = prompt(case, arm)
    for i in range(MAX_TURNS):
        event = request(messages)
        events.append(event)
        status, value = step(case, arm, event["text"], directory / str(i))
        if status != "continue":
            return status
        event["result"] = value
        append_result(messages, event)
    return "limit"


def grade(case, arm, events, status):
    """Re-execute every tool. A missing, forged or stale result invalidates the record."""
    if arm not in ARMS or len(events) > MAX_TURNS:
        raise ValueError("invalid arm or turn count")
    observed = set()
    stamps = set()
    answer = None
    terminal = "continue"
    errors = 0
    with TemporaryDirectory() as work:
        for i, event in enumerate(events):
            if terminal != "continue":
                raise ValueError("event after terminal action")
            terminal, value = step(case, arm, event["text"], Path(work) / str(i))
            if terminal != "continue":
                if "result" in event:
                    raise ValueError("terminal action cannot supply tool result")
                answer = value
                continue
            if json.dumps(event.get("result"), sort_keys=True) != json.dumps(value, sort_keys=True):
                raise ValueError("tool result does not replay")
            if "error" in value:
                errors += 1
            elif "orders" in value or "assets" in value:
                observed.update(value.keys())
            elif "observations" in value and "site_name" in value:
                rows = value["observations"]
                if (value["site_name"], value["asset_id"]) == (case.site, case.gold["asset"]) and any(
                        case.gold["sensor"] in r for r in rows):
                    stamps.update(r["timestamp"] for r in rows)
                    if stamps == {r["timestamp"] for r in case.history
                                  if r["asset_id"] == case.gold["asset"]}:
                        observed.add("inspection")
            elif case.family in ("telemetry", "long") and value["site"] == case.site:
                facts = {k: value[k] for k in case.gold if k != "work_order"}
                if compare(json.dumps(dict(facts, work_order=case.work_order)), case.gold)[0]:
                    observed.add("inspection")
    if terminal == "continue" and len(events) == MAX_TURNS:
        terminal = "limit"
    if status != terminal or status == "continue":
        raise ValueError("inconsistent stop reason")
    required = {"orders"}
    if case.work_order is not None:
        required.add("assets")
    if case.family in ("telemetry", "long"):
        required.add("inspection")
    strict = status == "finished" and compare(json.dumps(answer), case.gold)[0]
    return dict(strict=strict, verified=None if arm == "direct" else strict and required <= observed,
                evidence=sorted(observed), missing=sorted(required - observed) if arm != "direct" else [],
                tool_errors=errors, turns=len(events))


def scripted(case, arm):
    """Oracle positive control for reachability, never an inference result."""
    if arm != "direct":
        yield {"tool": "orders"}
        if case.work_order is not None:
            yield {"tool": "assets"}
        if case.family == "long" and arm == "raw":
            target = resolve(case, case.work_order)
            total = sum(r["asset_id"] == target["asset"] for r in case.history)
            for start in range(0, total, PAGE):
                yield dict(tool="history", **target, **({"cursor": str(start)} if start else {}))
        elif case.family in ("telemetry", "long"):
            if arm == "repaired" and case.family == "telemetry":
                yield dict(tool="inspect_order", work_order=case.work_order)
            else:
                yield dict(tool="inspect", **resolve(case, case.work_order))
    yield case.gold if arm == "direct" else {"tool": "finish", "answer": case.gold}
