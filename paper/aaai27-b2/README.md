# AAAI-27 Bridge B2 short paper

"From Agent Benchmarks to Deployment Evidence", Montréal, Feb 16-17 2027 (in person).
Deadline: **Dec 5 2026, AoE** (Dec 6, about 14:00 Helsinki). Format: 2-4 page short
paper, AAAI-27 template, OpenReview, non-archival.

Files: `main.tex` (draft), `references.bib`, `EVIDENCE.md` (every number to its source).

## Before submitting

- [ ] Read the B2 call for papers: confirm the deadline, page limit (with or without references), anonymity, OpenReview venue link, and whether remote presentation exists.
- [ ] OpenReview profile is active (create it with an institutional email if possible; moderation can take time).
- [ ] Decide the affiliation; clear it with your manager if it is Turku UAS / CoRe.
- [ ] Download the AAAI-27 Author Kit, swap the style line in `main.tex`, and compile on Overleaf.
- [ ] Fit to 4 pages. If you need to cut, cut from "Measurement Checks in Code" first; keep the ladder table and the five cases.
- [ ] Verify both bibliography entries against the live pages.
- [ ] Re-check every number against `EVIDENCE.md`.
- [ ] Run `python3 paper/aaai27-b2/style_check.py`; it must report 0 hits after any edit.
- [ ] Verify the CODS retrospective (arXiv 2605.08518): r = 0.69 planning, r = -0.13 execution, author list.
- [ ] If the 4-page limit includes references, trim (current preview: body plus references fill 4 pages).
- [ ] Regenerate evidence: `python3 paper/aaai27-b2/make_figure.py` and `python3 evidence_card.py --all`.
- [ ] At submission, tag the exact commit the paper cites:
      `git tag -a aaai27-b2-submission -m "AAAI-27 Bridge B2 submission" && git push origin aaai27-b2-submission`
- [ ] Submit by Dec 5 AoE. Aim for Dec 4 evening Helsinki time.
