"""Reference grader written from PROTOCOL.md (with its amendments) and raw records only.

Its author saw the protocol, tool schemas and redacted attempts, but not agent.py, the
answer key or any grade. Keep it free of imports from this package.

Usage: python reference_grader.py ATTEMPTS.jsonl FIXTURES.json > grades.jsonl
"""
import hashlib
import json
import re
import sys

MAX_ACTIONS, DEADLINE_S, PAGE = 8, 300, 1000
SHORT_PAGE = 4  # page size behind a short inspection's "pages"; inferred from data, not in the protocol
BAD_CALL = "invalid action or unresolved registry entry"
INTS = {"count", "observations", "n_anomalies"}


def resolve(case):
    """Return (expected answer, target or None) from the question text and records."""
    q = case["question"]
    if q.startswith("Count work orders"):
        site = re.search(r"exact site (\S+) with", q).group(1)
        rows = [o for o in case["orders"] if o["site"] == site]
        for key, word in (("worktype", "worktype"), ("status", "status")):
            m = re.search(rf"\b{word} ([A-Z]+(?: or [A-Z]+)*)", q)
            if m:
                rows = [o for o in rows if o[key] in m.group(1).split(" or ")]
        return len(rows), None
    site, wo = re.match(r"At (\S+), resolve work order (\w+)", q).groups()
    orders = [o for o in case["orders"] if (o["site"], o["work_order"]) == (site, wo)]
    assets = [a for a in case["assets"]
              if len(orders) == 1 and (a["site"], a["asset_id"]) == (site, orders[0]["asset_id"])]
    if len(assets) != 1:
        return {"abstain": "asset"}, None
    name = assets[0]["asset"]
    sensor = f"{name} {orders[0]['measurement']}"
    if assets[0]["sensors"].count(sensor) != 1:
        return {"abstain": "sensor"}, None
    answer = {"work_order": wo, "asset": name, "sensor": sensor}
    m = re.search(r"strictly above (-?\d+(?:\.\d+)?)", q)
    if m:
        s = summarize(case, name, sensor, float(m.group(1)))
        answer.update({k: s[k] for k in ("observations", "n_anomalies", "start", "end")})
    return answer, (site, name, sensor)


def rows_of(case, asset):
    return sorted((r for r in case["history"] if r["asset_id"] == asset), key=lambda r: r["timestamp"])


def summarize(case, asset, sensor, threshold):
    rows = rows_of(case, asset)
    kept = [(r["timestamp"], r[sensor]) for r in rows if r.get(sensor) is not None]
    labels = bytes(v > threshold for _, v in kept)
    return {"observations": len(kept), "n_anomalies": sum(labels),
            "start": kept[0][0] if kept else None, "end": kept[-1][0] if kept else None,
            "labels_sha256": hashlib.sha256(labels).hexdigest(),
            "pages": -(-len(rows) // (PAGE if len(rows) > PAGE else SHORT_PAGE))}


def no_duplicates(pairs):
    if len({k for k, _ in pairs}) != len(pairs):
        raise ValueError("duplicated key")
    return dict(pairs)


def parse(text):
    """(ok, value) for exactly one JSON value without duplicated keys."""
    try:
        return True, json.loads(text, object_pairs_hook=no_duplicates)
    except (ValueError, TypeError):
        return False, None


def coerce(call):
    """Tool arguments with blanks omitted and plain integers converted; None if unusable."""
    ok, args = parse(call["arguments"])
    if not ok or not isinstance(args, dict):
        return None
    out = {}
    for k, v in args.items():
        if v is None or (isinstance(v, str) and not v.strip()):
            continue
        if k in INTS and isinstance(v, str) and re.fullmatch(r"-?\d+", v):
            v = int(v)
        elif k not in INTS and type(v) is int:
            v = str(v)
        out[k] = v
    return out


def finish_fields(case):
    if case["question"].startswith("Count work orders"):
        return {"count"}
    extra = {"observations", "n_anomalies", "start", "end"} if case["threshold"] is not None else set()
    return {"work_order", "asset", "sensor", "abstain"} | extra


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return a == b


def execute(case, arm, name, args):
    """What the harness should have returned: (error string or None, expected fields, evidence info)."""
    long, thr = case["family"] == "long", case["threshold"]
    if name in ("orders", "assets"):
        return None, {name: case[name]}, None
    allowed = set()
    if thr is not None:
        allowed = {"history"} if long else {"inspect"}
        if arm == "repaired":
            allowed.add("inspect" if long else "inspect_order")
    if name not in allowed:
        return "unsupported action", None, None
    if args is None or any(not isinstance(v, str) for v in args.values()):
        return BAD_CALL, None, None
    if name == "inspect_order":
        if set(args) != {"work_order"}:
            return BAD_CALL, None, None
        orders = [o for o in case["orders"] if (o["site"], o["work_order"]) == (case["site"], args["work_order"])]
        assets = [a for o in orders for a in case["assets"]
                  if (a["site"], a["asset_id"]) == (o["site"], o["asset_id"])]
        if len(orders) != 1 or len(assets) != 1:
            return BAD_CALL, None, None
        site, asset = case["site"], assets[0]["asset"]
        sensor = f"{asset} {orders[0]['measurement']}"
    else:
        need = {"site", "asset", "sensor"}
        if not need <= set(args) <= need | ({"cursor"} if name == "history" else set()):
            return BAD_CALL, None, None
        site, asset, sensor = args["site"], args["asset"], args["sensor"]
    hits = [a for a in case["assets"] if (a["site"], a["asset"]) == (site, asset)]
    if len(hits) != 1 or hits[0]["sensors"].count(sensor) != 1:
        return BAD_CALL, None, None
    target = (site, asset, sensor)
    if name != "history":
        return None, dict(summarize(case, asset, sensor, thr), site=site, asset=asset, sensor=sensor), target
    cursor = args.get("cursor", "0")
    if not re.fullmatch(r"\d+", cursor):
        return BAD_CALL, None, None
    start, total = int(cursor), len(rows_of(case, asset))
    end = min(start + PAGE, total)
    expected = {"returned": max(end - start, 0), "next_cursor": str(end) if end < total else None}
    return None, expected, (target, start, end, total)


def grade(a, case, digests):
    answer, target = resolve(case)
    arm, status, events = a["arm"], a["status"], a["events"]
    problems, submitted, done = [], None, False
    seen = {"orders": False, "assets": False, "inspection": False}
    shortcut, covered = False, []

    if arm == "direct":
        ok, submitted = parse(events[0].get("text")) if len(events) == 1 else (False, None)
        done = ok
        if len(events) != 1 or any(e.get("tool_calls") or "result" in e for e in events):
            problems.append("direct arm has tool activity or not exactly one response")
        if status != ("finished" if ok else "invalid") and status != "timeout":
            problems.append(f"status {status} but response {'parses' if ok else 'does not parse'}")
    else:
        for i, e in enumerate(events):
            if done:
                problems.append(f"event {i} after a valid finish")
                break
            calls, result = e.get("tool_calls") or [], e.get("result")
            call = calls[0]["function"] if calls else {}
            name = call.get("name")
            args = coerce(call) if calls else None
            expected = info = None
            if name == "finish":
                fields = finish_fields(case)
                good = bool(args) and set(args) <= fields and all(
                    type(v) is (int if k in INTS else str) for k, v in args.items())
                if good:
                    done, submitted = True, args.get("count") if fields == {"count"} else args
                    if result is not None:
                        problems.append(f"event {i}: valid finish has a result")
                    continue
                error = "invalid finish fields"
            elif name in ("orders", "assets", "inspect", "inspect_order", "history"):
                error, expected, info = execute(case, arm, name, args)
            else:
                error = "no valid tool call"
            if result is None:
                problems.append(f"event {i}: missing result for {name}")
                continue
            if error:
                if result.get("error") != error:
                    problems.append(f"event {i}: {name} should fail with '{error}', recorded {str(result)[:80]}")
                continue
            bad = [k for k, v in expected.items() if not same(result.get(k, "<absent>"), v)]
            if "error" in result or bad:
                problems.append(f"event {i}: {name} result mismatch {result.get('error') or bad}")
                continue
            # file/page serialisation is unspecified, so digests are only checked for agreement
            for key in ("sha256", "page_sha256"):
                if key in result:
                    k = (case["id"], key, info[0] if key == "page_sha256" else info,
                         info[1] if key == "page_sha256" else None)
                    if digests.setdefault(k, result[key]) != result[key]:
                        problems.append(f"event {i}: {key} differs from an identical call elsewhere")
            if name in ("orders", "assets"):
                seen[name] = True
            elif name == "history":
                if info[0] == target:
                    covered.append(info[1:])
            elif name == "inspect_order" and args["work_order"] == case["work_order"]:
                shortcut = True
                seen["inspection"] |= target is not None
            elif info == target:
                seen["inspection"] = True

        if done != (status == "finished"):
            problems.append(f"status {status} but {'has' if done else 'lacks'} a valid finish")
        if status == "limit" and len(events) != MAX_ACTIONS:
            problems.append(f"status limit with {len(events)} actions")
        if status not in ("finished", "limit", "timeout"):
            problems.append(f"unexpected tool-arm status {status}")
        if len(events) > MAX_ACTIONS:
            problems.append("more than eight actions")

    if covered:
        reach = 0
        for start, end, total in sorted(covered):
            if start <= reach:
                reach = max(reach, end)
        seen["inspection"] |= reach >= covered[0][2]
    if "turns" in a and a["turns"] != len(events):
        problems.append("turns differs from number of events")
    if "elapsed_s" in a and (a["elapsed_s"] >= DEADLINE_S) != (status == "timeout"):
        problems.append(f"status {status} with elapsed {a['elapsed_s']:.1f}s")

    finished = status == "finished" and done
    strict = finished and same(submitted, answer)
    route = case["family"] in ("identity", "telemetry", "long") and target is not None
    hit = None
    if route:
        hit = bool(finished and isinstance(submitted, dict)
                   and submitted.get("asset") == target[1] and submitted.get("sensor") == target[2])
    family = case["family"]
    required = ({"orders"} if family == "count" else {"orders", "assets"}
                | ({"inspection"} if family in ("telemetry", "long") else set()))
    own = {k for k, v in seen.items() if v}
    credited = own | ({"orders", "assets"} if shortcut else set())
    verified = None if arm == "direct" else strict and required <= credited
    return {"strict": strict, "verified": verified, "target": hit, "evidence": sorted(credited),
            "rule_dependent": bool(verified) and not required <= own, "problems": problems}


def grade_all(attempts, fixtures):
    cases, digests = {c["id"]: c for c in fixtures}, {}
    return [grade(a, cases[a["case"]], digests) for a in attempts]


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        attempts = [json.loads(line) for line in f if line.strip()]
    with open(sys.argv[2]) as f:
        fixtures = json.load(f)
    for g in grade_all(attempts, fixtures):
        print(json.dumps(g))
