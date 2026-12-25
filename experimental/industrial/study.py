"""Plan, qualify and replay. No MLX dependency and no network access."""
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from . import agent, analysis
from .cases import cases

ROOT = Path(__file__).resolve().parents[2]
MODELS = {m["id"]: m["checkpoint"] for m in json.loads((ROOT / "aob/pilot.json").read_text())["models"]}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def schedule(smoke):
    fixtures = cases(smoke=smoke)
    for rep in range(1, 2 if smoke else 4):
        ordered = sorted(fixtures, key=lambda c: digest([rep, c.id]))
        for i, case in enumerate(ordered):
            for model in list(MODELS)[::(-1 if (i + rep) % 2 else 1)]:
                offset = (fixtures.index(case) + list(MODELS).index(model) + rep - 1) % 3
                family = [c.id for c in fixtures if c.family == case.family]
                base = agent.ARMS[::-1] if family.index(case.id) % 2 else agent.ARMS
                arms = base[offset:] + base[:offset]
                for arm in arms:
                    yield dict(model=model, arm=arm, case=case.id, family=case.family, repeat=rep)


def controls():
    checked = 0
    with TemporaryDirectory() as work:
        for case in cases() + cases(smoke=True):
            for arm in agent.ARMS:
                events = []
                actions = agent.scripted(case, arm)
                status = agent.run(case, arm, lambda _: agent.reply(arm, next(actions)),
                                   Path(work) / case.id / arm, events)
                result = agent.grade(case, arm, events, status)
                if not result["strict"] or result["verified"] is False:
                    raise ValueError(f"{case.id} {arm} positive control failed")
                if arm != "direct":
                    guessed = agent.grade(case, arm, events[-1:], status)
                    if guessed["verified"] or not guessed["strict"]:
                        raise ValueError("answer/evidence separation failed")
                checked += 1
    return checked


def design(smoke):
    interface = digest([[agent.prompt(c, a), agent.tools(c, a)] for c in cases(smoke=smoke) for a in agent.ARMS])
    return dict(phase="smoke" if smoke else "study", schedule=list(schedule(smoke)), interface=interface,
                fixtures=digest([asdict(c) for c in cases(smoke=smoke)]),
                turns=agent.MAX_TURNS, tokens=agent.MAX_TOKENS, seconds=agent.SECONDS,
                temperature=0, models=MODELS)


def read(path):
    return json.loads(path.read_text())


def score(case, arm, status, events):
    actions = [agent.action_of(e) for e in events]
    added = "inspect" if case.family == "long" else "inspect_order"
    shortcuts = sum(isinstance(a, dict) and a.get("tool") == added for a in actions)
    if status in analysis.UNKNOWN:
        result = dict(strict=False, verified=None if arm == "direct" else False, turns=len(events),
                      target=agent.target(case, None))
    else:
        result = agent.grade(case, arm, events, status)
    return dict(result, shortcut_attempts=shortcuts, threshold_supplied=case.threshold is not None)


def body(messages, template, tokens, nonce, tools=None):
    first = {"role": "user", "content": f"[Request ID {nonce}] " + messages[0]["content"]}
    return dict(messages=[first, *messages[1:]], temperature=0, max_tokens=tokens,
                stream=False, chat_template_kwargs=template, **({"tools": tools} if tools else {}))


def validate(slot, spec, manifest, case):
    row = read(slot / "result.json")
    if (digest(row) != read(slot / "seal.json") or row["manifest"] != digest(manifest)
            or any(row[k] != v for k, v in spec.items())
            or row["versions"] != manifest["versions"]
            or row["checkpoint"] != manifest["checkpoints"][spec["model"]]):
        raise ValueError(f"trial integrity failure {slot}")
    messages = agent.prompt(case, row["arm"])
    for event in row["events"]:
        expected = body(messages, row["checkpoint"]["template"], agent.MAX_TOKENS, event["nonce"],
                        agent.tools(case, row["arm"]))
        if (event["request_sha256"] != digest(expected)
                or any(type(event["usage"][k]) is not int or event["usage"][k] < 0
                       for k in ("prompt_tokens", "completion_tokens"))):
            raise ValueError(f"request mismatch {slot}")
        if "result" in event:
            agent.append_result(messages, event)
    if row["status"] not in analysis.UNKNOWN and not 0 <= row["elapsed_s"] < agent.SECONDS:
        raise ValueError("invalid trial duration")
    grade = score(case, row["arm"], row["status"], row["events"])
    if any(row[k] != v for k, v in grade.items()):
        raise ValueError(f"grade mismatch {slot}")
    return row


def report(folder, smoke):
    """Refuse incomplete batches and re-grade all completed episodes before reporting."""
    manifest = read(folder / "manifest.json")
    expected = design(smoke)
    if manifest["design"] != expected or digest(read(folder / "fixtures.json")) != expected["fixtures"]:
        raise ValueError("design changed")
    fixtures = {c.id: c for c in cases(smoke=smoke)}
    rows = []
    for i, spec in enumerate(expected["schedule"]):
        path = folder / f"{i:04d}" / "result.json"
        if not path.is_file():
            raise ValueError(f"missing result {i}")
        rows.append(validate(path.parent, spec, manifest, fixtures[spec["case"]]))
    result = analysis.summarize(rows)
    result["shortcut_attempts"] = {
        model: sum(r["shortcut_attempts"] for r in rows if r["model"] == model and r["arm"] == "repaired")
        for model in MODELS}
    result.update(manifest=digest(manifest), phase=expected["phase"])
    return result
