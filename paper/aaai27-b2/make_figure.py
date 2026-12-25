#!/usr/bin/env python3
"""Figure 1: response-end time against prompt length, from the committed replicated study.

Reads every kept (non-discarded, ok) trial under
results/replicated/m4-4bit-clean-20261202/sessions/, takes the median per session,
then plots the median of session medians with the min-max of session medians.
x is each model's own prompt-token count (tokenizers differ).

  python3 paper/aaai27-b2/make_figure.py   # writes paper/aaai27-b2/fig_endpoint.pdf
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42  # TrueType; AAAI rejects Type 3 fonts
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import registry

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "results/replicated/m4-4bit-clean-20261202/sessions"
REGIMES = ("short", "medium", "long")
MARKERS = ("o", "s", "^", "D")  # one per model, so the lines stay distinct in greyscale
# Vendor card value. Result rows recorded an unsourced 1.3 (see registry.py).
VENDOR_ACTIVE_B = {"lfm2.5-8b-a1b": 1.5}


def collect(study=STUDY):
    per_session = defaultdict(list)  # (model, regime, session) -> wall_s values
    meta, tokens = {}, {}
    for path in sorted(study.glob("*/raw/*/*/*.json")):
        if path.name == "summary.json":
            continue
        row = json.loads(path.read_text())
        if row.get("discarded") or not row.get("ok"):
            continue
        key = (row["model_id"], row["prompt"])
        per_session[key + (row["session_id"],)].append(row["wall_s"])
        tokens.setdefault(key, set()).add((row["prompt_tokens"], row["generation_tokens"]))
        meta[row["model_id"]] = row
    out = defaultdict(dict)
    for (model, regime, _), walls in per_session.items():
        out[model].setdefault(regime, []).append(statistics.median(walls))
    return out, meta, tokens


def label(row):
    pub = row["publisher"].replace("third-party:", "third-party ")
    # Active parameters only for MoE; Nemotron's E4B is an effective label (AGENTS.md).
    moe = "MoE" in registry.get_model(row["model_id"]).arch
    active = f", {VENDOR_ACTIVE_B[row['model_id']]}B active" if moe else ""
    name = row["model_name"].replace("NVIDIA ", "").replace(" E4B", "")
    return f"{name} ({pub}, {row['bits_per_weight']:.2f} bpw{active})"


def main():
    data, meta, tokens = collect()
    fig, ax = plt.subplots(figsize=(3.3, 2.9))
    for model, marker in zip(sorted(data), MARKERS, strict=True):
        xs, ys, lo, hi = [], [], [], []
        for regime in REGIMES:
            sessions = data[model][regime]
            (pt, _gen), = tokens[(model, regime)]  # fixed prompt: one token count per model
            med = statistics.median(sessions)
            xs.append(pt)
            ys.append(med)
            lo.append(med - min(sessions))
            hi.append(max(sessions) - med)
        ax.errorbar(xs, ys, yerr=[lo, hi], marker=marker, ms=3, lw=1, capsize=2,
                    label=label(meta[model]))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Prompt tokens (each model's tokenizer)", fontsize=7)
    ax.set_ylabel("Response-end time (s)", fontsize=7)
    ax.tick_params(labelsize=6)
    ax.legend(fontsize=5.5, loc="upper center", bbox_to_anchor=(0.45, -0.22),
              ncol=1, frameon=False)
    fig.tight_layout()
    fig.savefig(HERE / "fig_endpoint.pdf")
    for model in sorted(data):
        print(model, {r: round(statistics.median(data[model][r]), 3) for r in REGIMES},
              "sessions:", {r: len(data[model][r]) for r in REGIMES})


if __name__ == "__main__":
    main()
