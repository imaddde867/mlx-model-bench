#!/usr/bin/env bash
# Build the arXiv preprint and bundle its sources for upload.
# Usage: bash paper/aaai27-b2/make_arxiv.sh [--allow-pending]
# Output (git-ignored scratch): paper/aaai27-b2/build/main.pdf and build/arxiv-src.tar.gz
# arXiv does not run BibTeX, so the bundle ships main.bbl instead of references.bib.
set -euo pipefail
cd "$(dirname "$0")"
allow_pending=${1:-}

python3 style_check.py main.tex

out=build
rm -rf "$out" && mkdir -p "$out/src"
cp aaai2027.sty aaai2027.bst references.bib fig_outlined.pdf "$out/src/"
# arXiv publishes the source, so leave working comments out of the bundle.
sed '/^%/d' main.tex > "$out/src/main.tex"
(
  cd "$out/src"
  fail() { echo "$1 failed; see $out/$2" >&2; exit 1; }
  pdflatex -interaction=nonstopmode -halt-on-error main.tex > ../latex-pass1.log || fail pdflatex latex-pass1.log
  bibtex main > ../bibtex.log || fail bibtex bibtex.log
  pdflatex -interaction=nonstopmode -halt-on-error main.tex > ../latex-pass2.log || fail pdflatex latex-pass2.log
  pdflatex -interaction=nonstopmode -halt-on-error main.tex > ../latex.log || fail pdflatex latex.log
)
if grep -qE "undefined|Citation .* undefined" "$out/latex.log"; then
  echo "unresolved references; see $out/latex.log" >&2; exit 1
fi
cp "$out/src/main.pdf" "$out/main.pdf"

# Read the text first: with pipefail, grep -q closing the pipe early would hide a match.
pdftotext "$out/main.pdf" "$out/main.txt"
# Check the source too: TeX may hyphenate or split the marker in the PDF text.
if grep -q "PENDING" "$out/main.txt" || grep -qE '^[^%]*\\pending\{' main.tex; then
  if [[ "$allow_pending" != "--allow-pending" ]]; then
    echo "main.tex still has \\pending{} placeholders; not bundling." >&2
    exit 1
  fi
  echo "warning: bundling with placeholders (--allow-pending); do not upload this." >&2
fi

tar -czf "$out/arxiv-src.tar.gz" -C "$out/src" main.tex main.bbl aaai2027.sty fig_outlined.pdf
pdfinfo "$out/main.pdf" | grep -E "Pages|Title"
echo "bundle: $out/arxiv-src.tar.gz"
