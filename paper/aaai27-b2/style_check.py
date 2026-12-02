#!/usr/bin/env python3
"""Flag promotional or formulaic phrasing in the paper's prose. Exit 1 on any hit.

Usage: python3 paper/aaai27-b2/style_check.py [main.tex]
A hit is a prompt to rewrite the sentence, not an automatic fix.
"""
import re
import sys
from pathlib import Path

PATTERNS = {
    r"---|—": "em dash",
    r"\?\s*(\}|$)": "rhetorical question",
    r"\b(delve|crucial|notably|leverage|robust|landscape|seamless|pivotal|"
    r"groundbreaking|novel|cutting-edge|unlock|journey|powerful|"
    r"deliberately|honestly|uncomfortable|lesson|fully open|concrete)\b": "promotional or filler word",
    r"\bnot only\b|\bwhich is its value\b|\bnever had\b|\bthat is where\b": "slogan construction",
    r"^\s*(But|And|So)\b": "conversational sentence opener",
    r"\b(clearly|obviously|simply|very|really)\b": "intensifier",
}
SKIP = re.compile(r"^\s*(%|\\(usepackage|documentclass|def|set|pdfinfo|label|bibliography|toprule|midrule|bottomrule))")


def main(path):
    hits = 0
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if SKIP.match(line):
            continue
        text = line.split("%")[0]
        for pat, why in PATTERNS.items():
            for m in re.finditer(pat, text, flags=re.IGNORECASE if why != "conversational sentence opener" else 0):
                print(f"{path}:{n}: {why}: {m.group(0).strip()!r}")
                hits += 1
    print(f"{hits} hit(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("main.tex")))
