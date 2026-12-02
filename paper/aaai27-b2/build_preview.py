#!/usr/bin/env python3
"""Build an approximate two-column preview PDF without the AAAI-27 style file.

The official submission must be compiled with the AAAI-27 Author Kit; this preview
only approximates its layout so the text and page count can be checked locally.
Needs pdflatex and bibtex (MacTeX, or `brew install --cask basictex` plus
`sudo tlmgr install natbib caption booktabs`).

  python3 paper/aaai27-b2/build_preview.py      # writes paper/aaai27-b2/preview/main.pdf
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "preview"

SWAPS = [
    (r"\documentclass[letterpaper]{article}", r"\documentclass[letterpaper,10pt,twocolumn]{article}"),
    (r"\usepackage[submission]{aaai2026}  % TODO(kit): swap for the AAAI-27 style file",
     "\\usepackage[margin=0.75in,columnsep=0.33in]{geometry}\n\\newcommand{\\affiliations}[1]{\\gdef\\theaffil{#1}}"),
    (r"\setcounter{secnumdepth}{0}", r"\setcounter{secnumdepth}{0}\bibliographystyle{plainnat}"),
    (r"\begin{document}", "\\begin{document}\n\\author{Imad Eddine El Mouss\\\\\\small\\theaffil}"),
]


def main():
    for tool in ("pdflatex", "bibtex"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found; install MacTeX or BasicTeX first")
    OUT.mkdir(exist_ok=True)
    tex = (HERE / "main.tex").read_text()
    for old, new in SWAPS:
        if old not in tex:
            sys.exit(f"main.tex no longer contains {old!r}; update SWAPS")
        tex = tex.replace(old, new, 1)
    (OUT / "main.tex").write_text(tex)
    for name in ("references.bib", "fig_endpoint.pdf"):
        shutil.copy(HERE / name, OUT / name)
    for f in OUT.glob("main.*"):
        if f.suffix in (".aux", ".bbl", ".blg", ".log"):
            f.unlink()
    steps = [["pdflatex", "-interaction=nonstopmode", "main"], ["bibtex", "main"],
             ["pdflatex", "-interaction=nonstopmode", "main"], ["pdflatex", "-interaction=nonstopmode", "main"]]
    for cmd in steps:
        subprocess.run(cmd, cwd=OUT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    log = (OUT / "main.log").read_text(errors="replace")
    errors = [line for line in log.splitlines() if line.startswith("!")]
    written = [line for line in log.splitlines() if line.startswith("Output written")]
    print("\n".join(errors + written) or "no output; see preview/main.log")
    sys.exit(1 if errors or not written else 0)


if __name__ == "__main__":
    main()
