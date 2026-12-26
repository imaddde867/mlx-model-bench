#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp main.tex references.bib fig_outlined.pdf "$work/"
(
  cd "$work"
  compile() {
    pdflatex -interaction=nonstopmode -halt-on-error main.tex >compile.log || { tail -30 compile.log; exit 1; }
  }
  compile
  bibtex main
  compile
  compile
  if grep -E 'undefined|Overfull|Rerun to get|multiply defined' compile.log; then exit 1; fi
  COPYFILE_DISABLE=1 tar -czf arxiv-src.tar.gz main.tex main.bbl fig_outlined.pdf
  mkdir upload
  cd upload
  tar xzf ../arxiv-src.tar.gz
  compile
  compile
  compile
  if grep -E 'undefined|Overfull|Rerun to get|multiply defined' compile.log; then exit 1; fi
  grep 'Output written' compile.log
  if command -v pdftotext >/dev/null; then
    diff <(pdftotext ../main.pdf -) <(pdftotext main.pdf -)
  fi
)
cp "$work/upload/main.pdf" "$work/arxiv-src.tar.gz" build/
