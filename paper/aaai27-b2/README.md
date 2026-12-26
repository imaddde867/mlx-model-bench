# AAAI-27 Bridge B2 short paper

"From Agent Benchmarks to Deployment Evidence", Montréal, Feb 16-17 2027 (in person).
Deadline: **Dec 7 2026, AoE** (Dec 8, about 13:59 Helsinki). Format: 2-4 page short
paper, AAAI-27 template, OpenReview, non-archival.

Files: `main.tex` (draft), `references.bib`, `EVIDENCE.md` (every number to its source).

## Before submitting

- [ ] Read the B2 call for papers: confirm the deadline, page limit (with or without references), anonymity, OpenReview venue link, and whether remote presentation exists.
- [ ] OpenReview profile is active (create it with an institutional email if possible; moderation can take time).
- [ ] Decide the affiliation; clear it with your manager if it is Turku UAS / CoRe.
- [ ] Download the AAAI-27 Author Kit, swap the style line in `main.tex`, and compile on Overleaf.
- [ ] Fit to 4 pages. If you need to cut, cut from "Measurement Checks in Code" first; keep the ladder table and the five cases.
- [ ] Verify the bibliography against the live pages (all 9 entries searched 2026-12-02; AssetOpsBench title corrected to the one all arXiv versions carry).
- [ ] Re-check every number against `EVIDENCE.md`.
- [ ] Run `python3 paper/aaai27-b2/style_check.py`; it must report 0 hits after any edit.
- [ ] If the 4-page limit includes references, trim (current preview: body plus references fill 4 pages).
- [ ] Regenerate evidence: `python3 paper/aaai27-b2/make_figure.py` and `python3 evidence_card.py --all`.
      After `make_figure.py`, re-outline the figure fonts (the paper includes the outlined copy):
      `cd paper/aaai27-b2 && gs -o fig_outlined.pdf -sDEVICE=pdfwrite -dNoOutputFonts fig_endpoint.pdf`
- [ ] At submission, tag the exact commit the paper cites:
      `git tag -a aaai27-b2-submission -m "AAAI-27 Bridge B2 submission" && git push origin aaai27-b2-submission`
- [ ] Submit by Dec 7 AoE. Aim for Dec 6 evening Helsinki time.

## Accepted; arXiv preprint revision (Dec 2026)

Accepted 14 Dec 2026 (non-archival). The submitted text stays at tag `aaai27-b2-submission`;
`main.tex` on this branch is the arXiv preprint (author block, `[preprint]` option, acceptance
note in the first-page slug, de-anonymized repo citation, review-driven revisions).

Review points are tracked as issues #44 to #48. See [the matched results and historical repeats](EVIDENCE.md#reviewer-experiments-2026-12-21)
and the [round-3 runbook](../../aob/RERUN-r3.md). This is the preprint revision.
Keep the camera-ready version separate.

- Build and bundle: `bash paper/aaai27-b2/make_arxiv.sh` writes `build/main.pdf` and
  `build/arxiv-src.tar.gz` (ships `main.bbl`, since arXiv does not run BibTeX). It refuses to
  bundle while a `[PENDING: ...]` placeholder remains; `--allow-pending` builds a preview only.
- arXiv comments field: `6 pages, 1 figure, 2 tables. Accepted at the AAAI-27 Bridge Program B2
  (From Agent Benchmarks to Deployment Evidence), non-archival.` Leave journal-ref empty.
- Primary category cs.AI (cross-list cs.LG). First cs submission needs a personal endorser.
