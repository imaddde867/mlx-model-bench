"""Offline checks and supervised, resumable Mac runs."""
import argparse
import fcntl
import json
import re
from dataclasses import asdict

import sysinfo
from . import mac, study
from .cases import cases


def save(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def batch(root, smoke, condition, host, limit=None):
    fixtures = {c.id: c for c in cases(smoke=smoke)}
    manifest = dict(**host, condition=condition, design=study.design(smoke))
    if not smoke:
        prior = root / "smoke"
        if study.read(prior / "manifest.json") != dict(manifest, design=study.design(True)):
            raise ValueError("smoke configuration mismatch")
        study.report(prior, True)
        for i, _ in enumerate(study.schedule(True)):
            if study.read(prior / f"{i:04d}/result.json")["status"] in ("infrastructure", "interrupted"):
                raise ValueError("incomplete smoke, investigate and start a fresh smoke ID")
    folder = root / manifest["design"]["phase"]
    if not folder.exists():
        folder.mkdir()
        save(folder / "manifest.json", manifest)
        save(folder / "fixtures.json", [asdict(c) for c in fixtures.values()])
    if (study.read(folder / "manifest.json") != manifest or
            study.digest(study.read(folder / "fixtures.json")) != manifest["design"]["fixtures"]):
        raise ValueError("frozen batch changed")
    count = 0
    for i, spec in enumerate(manifest["design"]["schedule"]):
        slot = folder / f"{i:04d}"
        path = slot / "result.json"
        if path.exists():
            study.validate(slot, spec, manifest, fixtures[spec["case"]])
            continue
        if limit is not None and count >= limit:
            return
        if slot.exists():
            raise ValueError(f"unresolved partial trial {slot}, preserve it for review")
        snap = sysinfo.snapshot()
        if snap["power"] != "ac" or snap["low_power_mode"] != 0:
            raise ValueError("connect mains and disable Low Power Mode before starting")
        slot.mkdir()
        save(slot / "start.json", dict(**spec, started=mac.driver.now()))
        print(i, spec, flush=True)
        row = mac.attempt(spec, fixtures[spec["case"]], manifest, slot)
        save(path, row)
        save(slot / "seal.json", study.digest(row))
        count += 1
        if row["status"] in ("infrastructure", "interrupted"):
            raise ValueError(f"stopped after {slot}, inspect before continuing")
    print(json.dumps(study.report(folder, smoke), indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("check", "qualify", "smoke", "study", "report"))
    parser.add_argument("name", nargs="?")
    parser.add_argument("--condition", choices=("clean", "loaded"))
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.stage in ("check", "qualify"):
        print(study.controls(), "scripted checks passed")
        for smoke in (True, False):
            plan = study.design(smoke)
            print(plan["phase"], len(plan["schedule"]), study.digest(plan))
        if args.stage == "qualify":
            print(json.dumps(mac.qualification(), indent=2))
        return
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.name or ""):
        parser.error("provide a batch name")
    root = study.ROOT / "results/industrial" / args.name
    if args.stage == "report":
        print(json.dumps(study.report(root / "study", False), indent=2))
        return
    if not args.condition or (args.limit is not None and args.limit < 1):
        parser.error("declare --condition and use a positive limit")
    root.mkdir(parents=True, exist_ok=True)
    with (root.parent / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        study.controls()
        batch(root, args.stage == "smoke", args.condition, mac.qualification(), args.limit)


if __name__ == "__main__":
    main()
