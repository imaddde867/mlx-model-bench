"""Bounded native tool-calling agent and independent transcript replay for the industrial extension."""
import json
import re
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
TOOL_BASE = BASE.replace(" Return one JSON value only.", "")
GUIDE = """
Use the tools to look up records, one call per message. To submit, call finish with
only the fields the question requests.
Before submitting, read orders. Also read assets for any named order. For a requested
threshold analysis, @GOAL if present. If the order cannot
be resolved to an installed sensor, follow the question’s abstention instruction.
@ACCESS available only when the question specifies a threshold.
You have eight actions including finish. Tool errors consume one action."""


INTEGERS = ("count", "observations", "n_anomalies")


def tool(name, description, required=(), optional=()):
    text = {"site": "Exact site.", "asset": "Registry asset name.", "sensor": "Exact sensor name.",
            "work_order": "Work-order number.", "cursor": "next_cursor from the previous page.",
            "count": "Requested count.", "observations": "Number of non-null observations.",
            "n_anomalies": "Number of anomalies.", "start": "Earliest non-null timestamp.",
            "end": "Latest non-null timestamp.", "abstain": "Reason, only when the order cannot be resolved."}
    return dict(type="function", function=dict(name=name, description=description, parameters=dict(
        type="object", properties={k: dict(type="integer" if k in INTEGERS else "string", description=text[k]) for k in (*required, *optional)},
        required=list(required))))


def tools(case, arm):
    """Native tool definitions. Direct has none."""
    if arm == "direct":
        return None
    target = ("site", "asset", "sensor")
    inspection = tool("inspect", "Check a registered sensor at the question threshold.", target)
    listed = [tool("orders", "List work orders."),
              tool("assets", "List the asset registry and installed sensors.")]
    if case.family == "long":
        listed.append(tool("history", "Return up to 1000 history rows. While has_more is true, repeat with "
                           "cursor set to next_cursor.", target, ("cursor",)))
        if arm == "repaired":
            listed.append(inspection)
    else:
        listed.append(inspection)
        if arm == "repaired":
            listed.append(tool("inspect_order", "Resolve the order to a registered sensor and perform the "
                               "same inspection.", ("work_order",)))
    if case.family == "count":
        return [*listed, tool("finish", "Submit the final answer.", ("count",))]
    fields = ("work_order", "asset", "sensor")
    if case.threshold is not None:
        fields += ("observations", "n_anomalies", "start", "end")
    return [*listed, tool("finish", "Submit the final answer. Omit fields that do not apply.",
                          optional=(*fields, "abstain"))]


def prompt(case, arm):
    if arm not in ARMS:
        raise ValueError(arm)
    if arm == "direct":
        instructions = BASE + "\nAnswer the question directly."
    else:
        goal, access = (("check the complete history of the requested sensor", "History is")
                        if case.family == "long" else ("inspect the requested sensor", "Inspection is"))
        instructions = TOOL_BASE + GUIDE.replace("@GOAL", goal).replace("@ACCESS", access)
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


def action_of(event):
    """The first native call as one flat action, or None if there is no usable call."""
    calls = event["tool_calls"]
    if not calls:
        return None
    arguments = parse(calls[0]["function"]["arguments"])
    if not isinstance(arguments, dict) or "tool" in arguments:
        return None
    return dict(arguments, tool=calls[0]["function"]["name"])


def typed(case, arm, action):
    """Convert arguments to their declared types, as the server's MiniCPM5 parser already does."""
    schema = {t["function"]["name"]: t["function"]["parameters"]["properties"] for t in tools(case, arm)}
    kinds = {k: v["type"] for k, v in schema.get(action["tool"], {}).items()}
    out = {}
    for k, v in action.items():
        if kinds.get(k) == "string" and type(v) is int:
            v = str(v)
        elif kinds.get(k) == "integer" and isinstance(v, str) and re.fullmatch(r"-?[0-9]{1,9}", v.strip()):
            v = int(v)
        out[k] = v
    return out, kinds


def submission(case, action, kinds):
    """The answer in a finish call, or None if it has no usable fields. Blank fields count as omitted."""
    answer = {k: v for k, v in action.items() if k != "tool" and v is not None and v != ""}
    if not answer or not answer.keys() <= kinds.keys():
        return None
    return answer["count"] if case.family == "count" else answer


def step(case, arm, event, directory):
    if arm == "direct":
        answer = parse(event["text"])
        return ("finished" if answer is not None else "invalid"), answer
    action = action_of(event)
    if action is None:
        return "continue", {"error": "no valid tool call"}
    action, kinds = typed(case, arm, action)
    if action["tool"] == "finish":
        answer = submission(case, action, kinds)
        return ("continue", {"error": "invalid finish fields"}) if answer is None else ("finished", answer)
    return "continue", dispatch(case, arm, action, directory)


def append_result(messages, event):
    """Replay one call and its result. Later calls in the same message were never executed."""
    result = json.dumps(event["result"], sort_keys=True)
    if action_of(event) is None:
        messages.extend([{"role": "assistant", "content": event["text"]},
                         {"role": "user", "content": "Tool result\n" + result}])
        return
    call = event["tool_calls"][0]
    messages.extend([{"role": "assistant", "content": event["text"], "tool_calls": [call]},
                     {"role": "tool", "tool_call_id": call["id"], "name": call["function"]["name"],
                      "content": result}])


def run(case, arm, request, directory, events):
    messages = prompt(case, arm)
    for i in range(MAX_TURNS):
        event = request(messages)
        events.append(event)
        status, value = step(case, arm, event, directory / str(i))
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
            terminal, value = step(case, arm, event, Path(work) / str(i))
            if terminal != "continue":
                if "result" in event:
                    raise ValueError("terminal action cannot supply tool result")
                answer = value
                continue
            if json.dumps(event.get("result"), sort_keys=True) != json.dumps(value, sort_keys=True):
                raise ValueError("tool result does not replay")
            action = action_of(event)
            if (action and action["tool"] == "inspect_order" and "error" not in value
                    and str(action["work_order"]) == case.work_order):
                observed.update(("orders", "assets"))  # the shortcut performs both lookups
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
                tool_errors=errors, turns=len(events), target=target(case, answer))


def target(case, answer):
    """Secondary outcome: the submitted asset and sensor are right. None where no asset is expected."""
    if not isinstance(case.gold, dict) or "asset" not in case.gold:
        return None
    return isinstance(answer, dict) and all(answer.get(k) == case.gold[k] for k in ("asset", "sensor"))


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
    yield case.gold if arm == "direct" else dict(
        case.gold if isinstance(case.gold, dict) else {"count": case.gold}, tool="finish")


def reply(arm, action):
    """A model response carrying this action, for offline controls."""
    if arm == "direct":
        return dict(text=json.dumps(action), tool_calls=[])
    arguments = json.dumps({k: v for k, v in action.items() if k != "tool"})
    return dict(text="", tool_calls=[dict(id="0", type="function", function=dict(
        name=action["tool"], arguments=arguments))])
