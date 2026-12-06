#!/usr/bin/env python3
"""Write one blinded markdown file per correction-effort item (rating_items/itemNN.md).

Usage: python aob/rating_items.py [results dir]   (default: pilot.json "out")
Rebuilds the item order from the sheet seed, not from ratings_key.json, and checks
every item against ratings_blind.csv. Model, vendor, run and session names are
scrubbed using pilot.json and registry.py. Stdlib only.
"""

import csv
import json
import random
import re
import sys
from pathlib import Path

import analyze

sys.path.insert(0, str(analyze.ROOT))
import registry  # noqa: E402

CFG = analyze.CONFIG
AOB = Path(CFG["aob_dir"]).expanduser() / "src" / "couchdb" / "scenarios_data"


def model_words():
    words = set()
    for m in CFG["models"]:
        reg = registry.get_model(m["id"])
        org, name = reg.checkpoints[m["checkpoint"]].hf_repo.split("/")
        for w in (m["id"], reg.name, reg.vendor.split()[0], org, name):
            words.add(re.match(r"[A-Za-z]+", w).group(0).lower())
    return sorted(words)


SCRUB = [(re.compile(p, re.I), s) for p, s in [
    (r"tokenrouter/+\S*", "<model>"), (r"/Users/[^\s'\"]*", "<path>"),
    (r"\b((?:" + "|".join(model_words() + ["mlx"]) + r")[\w.\-]*)\b", "<model>"),
    (r"\b(" + "|".join(CFG["agents"]) + r")_\d+\b", "<run>"),
    (r"\bs\d+/", "<session>/")]]


def scrub(t):
    for p, s in SCRUB:
        t = p.sub(s, t)
    return t


def block(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    fence = "`" * (1 + max(map(len, re.findall(r"`+", text)), default=2))
    fence = fence.ljust(3, "`")
    return [fence, text, fence]


def item_md(row, r, traj):
    sd = AOB / f"scenario_{r['scenario']}"
    md = [f"# {row['item']} (scenario {r['scenario']})", "", "## Question", "",
          *block((sd / "question.txt").read_text().strip()), "", "## Ground truth", "",
          *block((sd / "groundtruth.txt").read_text().strip()), "", "## Tool calls", ""]
    calls = analyze.tool_calls(traj)
    if traj is None:
        md.append("No trajectory was recorded: the run did not complete.")
    elif not calls:
        md.append("No tool calls.")
    for k, tc in enumerate(calls, 1):
        output = tc.get("output")
        md += [f"### {k}. `{tc.get('name')}`", "", "Arguments:", "", *block(tc.get("input")),
               "", "Output:", "", *block(output if output is not None else "(none)"), ""]
    md += ["", "## Final answer", "", *block((traj or {}).get("answer") or ""), ""]
    return scrub("\n".join(md))


def main(out):
    tool = [r for r in analyze.collect(out) if r["agent"] == analyze.TOOL_AGENT]
    order = list(range(len(tool)))
    random.Random(analyze.sheet_seed(out)).shuffle(order)  # same order as analyze.rating_sheet
    with open(out / "ratings_blind.csv") as fh:
        sheet = list(csv.DictReader(fh))
    assert len(sheet) == len(order)
    dest = out / "rating_items"
    dest.mkdir(exist_ok=True)
    for n, (i, row) in enumerate(zip(order, sheet), 1):
        r = tool[i]
        assert row["item"] == f"item{n:02d}" and row["scenario"] == r["scenario"]
        assert row["answer"] == (r["answer"] or "")[:400] and int(row["tool_calls"]) == r["tool_calls"]
        assert row["servers_ok"] == " ".join(r["servers_ok"])
        tp = out / r["model"] / r["session"] / "trajectories" / f"{r['run_id']}.json"
        traj = analyze.load(tp) if tp.exists() else None
        (dest / f"{row['item']}.md").write_text(item_md(row, r, traj))
    print("wrote", len(sheet), "items; all CSV rows matched")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else analyze.ROOT / CFG["out"])
