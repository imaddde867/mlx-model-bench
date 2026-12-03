# Handoff: AAAI-27 Bridge B2 short paper

State as of **2026-12-02 evening, Helsinki**. Everything needed to continue is in this
branch (`paper/aaai27-b2`, PR #43). Read this file first in any new session.

## 1. Situation

- **Trigger:** an email from Dhaval Patel (IBM Research; first author of AssetOpsBench, arXiv
  2506.03828, and of the CODS 2025 retrospective, arXiv 2605.08518). It invited participation in
  **AAAI-27 Bridge B2, "From Agent Benchmarks to Deployment Evidence"**.
- **Venue facts (confirmed via search of the official AAAI bridge list):**
  - Montréal, Feb 16-17 2027, **in person**.
  - Submission through OpenReview. The link is on bench-to-evidence.github.io.
  - Short paper: 2-4 pages, AAAI-27 format, non-archival. Published work is welcome.
  - Registration is required on acceptance: Bridge-only about US$95, early rate until **Dec 15**.
  - No travel funding.
- **Deadline: Dec 7 2026 AoE** (moved from Dec 1; OpenReview due date 2026-12-08 11:59 UTC,
  about 13:59 Helsinki on Dec 8). Notifications Dec 13. **Target: submit Dec 6 evening.**
- **Checked 2026-12-02 on bench-to-evidence.github.io and the OpenReview API:**
  - Review appears double-blind: the submission form hides the author list from everyone except
    the organizers and the authors. The site states no anonymity rule. Anonymize.
  - Papers must be presented in person; a registered co-author or colleague may present.
    Remote attendees cannot present; they may submit a 1-page remote statement of interest instead.
  - Student Bridge-only registration is $45 until Dec 15.
  - Still unstated: whether the 4-page limit includes references.
- **AAAI policy:** the general publication policy says AI use must be documented in the
  manuscript. No AAAI-27-specific rule was found.

## 2. What exists (all committed here)

| Path | What |
|---|---|
| `paper/aaai27-b2/main.tex` | the paper (AAAI style line is a placeholder, see section 4) |
| `paper/aaai27-b2/references.bib` | 9 entries, all checked by web search on 2026-12-02 |
| `paper/aaai27-b2/fig_endpoint.pdf` | Figure 1, built by `make_figure.py` from the replicated trial files |
| `paper/aaai27-b2/make_figure.py` | regenerates Figure 1; prints the plotted values |
| `paper/aaai27-b2/EVIDENCE.md` | every number in the paper mapped to its source file |
| `paper/aaai27-b2/README.md` | submission checklist |
| `paper/aaai27-b2/style_check.py` | flags promotional or formulaic phrasing; must report 0 hits |
| `paper/aaai27-b2/preview/main.pdf` | latest compile with the AAAI-27 Author Kit (4 pages including references) |
| `evidence_card.py` | prints which ladder rungs each checkpoint's records support; produces the paper's table column |
| `tests/test_evidence_card.py` | 8 offline tests, including the committed 4-bit status and "studies never pool" |

Also fixed on this branch: the stale bits-per-weight ranges in `registry.py` and `AGENTS.md`
(now 4.50-8.53 across 12 checkpoints), and `README.md` now lists `evidence_card.py`.

**Two harness fixes made on Dec 2 (commit 9b7eeec), both needed for a "met" speed rung:**
- `sysinfo.parse_cpu_speed_limit` read macOS's "No CPU power status has been recorded" note as
  unknown. It means the CPU was never limited since boot, so it now reads 100%. This is why all
  20 October sessions carry an "unavailable thermal telemetry" caveat: a harness misread, not a
  missing sensor. The paper's "Recorded Machine Conditions" section must say so after the rerun.
- `evidence_card.speed()` pooled sessions across studies, so the flagged October sessions would
  have blocked "met" forever. It now judges each study separately and reports the best one.

**Verification at handoff:**
- 265 offline tests pass (`python3 -m unittest discover -s tests`).
- `style_check.py` reports 0 hits.
- `audit_p3_numeric.py --check` passes.
- CI is green on PR #43, and the PR has no merge conflict.

## 3. The paper in one paragraph

The paper proposes a **claim-evidence ladder** for deploying local models. Its rungs are:
checkpoint identity, runs on device, speed and memory, task accuracy, assistant quality, agent
reliability, and deployment for a task. It places the 4-bit checkpoints on the ladder using
`evidence_card.py`. It then describes the measurement checks the harness enforces, and the
problems that motivated each one: the template default, the prefix cache (about 150x), the
OptiQ engine allocation, incomplete runs, and rater position bias. Five cases show a
measurement choice changing or limiting a conclusion:
1. **Endpoint:** LFM2.5 is fastest at long prompts and slowest at short ones (Figure 1).
2. **Grader:** strict 4/12 vs audited 12/12, with the 1,024-token budget disclosed.
3. **Ceiling:** function-call JSON scores of 10/10 are not tool execution.
4. **Unit of analysis:** a +21% same-checkpoint repeat, which ran faster under load.
5. **Human ratings:** a position-bias spread of 1.37, and a 4x token cap for LFM2.5.

It also covers recorded machine conditions and related work (HELM, MLPerf Inference,
Madaan et al., Miller, Wang et al., ABC). It relates the ladder to AssetOpsBench's
scoring practice and to the CODS retrospective: planning r = 0.69 and execution r = -0.13,
and rescaling one composite-score term swaps the top two teams. It reports **no agent
results**. Running AssetOpsBench locally is future work.

## 4. Decisions (only Imad can make them)

1. **Anonymity.** Done: author block and `mlxbench` citation anonymized; the camera-ready values
   are kept as comments in `main.tex` and `references.bib`. Optional: an anonymous mirror
   (anonymous.4open.science) would let reviewers check the evidence; put its URL in `mlxbench`.
   Hold the AssetOpsBench issue until decisions are out (Dec 13).
2. **Affiliation.** Decided: independent researcher (camera-ready only).
3. **AI-assistance statement.** Decided: none. (The general AAAI policy asks for AI use to be
   documented; Imad declined. Do not add one.)
4. **AssetOpsBench citation title.** Resolved: arXiv v1-v4 all carry "Benchmarking AI Agents for Task Automation in Industrial Asset Operations and Maintenance"; the bib now uses it.
5. **Travel go/no-go before Dec 15.** It likely costs €1,200-2,000 with no funding, and a Canadian
   visitor visa (TRV) is likely required for a Moroccan passport. Check IRCC's processing time for
   applications made from Finland. If the event is in person only and there is no funding,
   withdraw early and politely.
6. **Verdict on the wording.** Applied on Dec 2: title now says "16 GB of Unified Memory";
   rung 1 is "Results trace to an exact checkpoint" (Hub revision, SHA-256 per weight file,
   publisher and bpw in every row); author block anonymized. Still open: travel (5) and the
   optional mirror (1).

## 5. Next actions

**Step 1 (Imad, tonight): clean speed rerun.** Plan frozen at
`results/replicated/m4-4bit-clean-20261202` (seed 20261202; same prompts, settings and weight
hashes as the October study). `replicated.py` refuses to run with tracked edits, so keep the tree
clean. Restart the Mac, plug it in, quit everything except Terminal (Claude, Safari, OrbStack;
pause Time Machine), then:
```bash
cd ~/Documents/GitHub/mlx-model-bench && python3 sysinfo.py
```
It must print no CAVEATS. Then run (about 45 minutes, 5 blocks x 4 models):
```bash
caffeinate -ims sh -c 'for b in 1 2 3 4 5; do .venv-mlxlm/bin/python replicated.py run results/replicated/m4-4bit-clean-20261202 --block $b --condition clean || exit 1; done'
```
If a block fails, the loop stops; rerun from that block number. Caveats come from the sysinfo
snapshots, not from the `clean` label, so a busy machine still shows up.

**Step 2: done 2026-12-03.** The clean study validated (20/20 sessions) and its report is at
`results/replicated/m4-4bit-clean-20261202/REPLICATED_STUDY.md`. All 20 sessions are still flagged
busy (post-restart indexing) but swap was 0 and the CPU limit read 100% throughout; cells agree with
October within 2.2%. The paper quotes the December study, reports both separately, and Figure 1
plots December (revert `STUDY` in `make_figure.py` to plot October instead). The ladder status is
unchanged, so the evidence-card test needed no edit. Original checklist:

**Step 2 (original): validate and swap numbers.** Report the rerun as a separate study, never
pooled with October.
- `replicated.py validate` and `replicated.py report` on the clean study.
- `python3 evidence_card.py --all`; update the ladder table in `main.tex` from its output.
- Update `test_committed_evidence_matches_paper_table` in `tests/test_evidence_card.py` to the new
  status list (currently `met, met, partly met, not met x4`).
- Rewrite "Recorded Machine Conditions" (the thermal caveat was a harness misread, fixed in
  9b7eeec) and every "20 sessions, all with condition warnings" mention (abstract, table).
- Figure 1: decide with Imad whether it plots the clean study; rerun `make_figure.py` if so.
- Add every new number to `EVIDENCE.md`; `style_check.py` 0 hits; full test suite; commit.

**Step 3 (Imad, by Dec 6): submission.**
- Overleaf with the AAAI-27 Author Kit: replace `\usepackage[submission]{aaai2026}` with the kit's
  style, upload `main.tex`, `references.bib`, `fig_endpoint.pdf`, compile, check 4 pages.
  (Local preview is stale: this Mac's `pdflatex.fmt` is missing.)
- OpenReview profile; send the reply to Dhaval (draft kept outside this public repo).
- Optional: anonymous.4open.science mirror, URL into the `mlxbench` bib entry.
- Merge PR #43, tag the merge commit, push the tag, and submit on OpenReview (Dec 6 evening;
  hard deadline Dec 7 AoE):
  ```bash
  git tag -a aaai27-b2-submission -m "AAAI-27 Bridge B2 submission"
  ```
  ```bash
  git push origin aaai27-b2-submission
  ```

**After submission**
- Open the AssetOpsBench issue (proposal only; draft kept outside this public repo).
- Delete the leftover remote branch:
  ```bash
  git push origin --delete claude/nice-knuth-wzqqs3
  ```
- Make the travel decision before Dec 15.

## 6. Rules that held throughout

- Commits are authored and committed by `imaddde867 <63160938+imaddde867@users.noreply.github.com>`.
  No co-author trailers, no tool names, no "generated with" lines (`AGENTS.md`).
- No new experiments for this deadline. No agent claims. The P4 pilot stays out of the paper.
- Every quoted number carries its model, checkpoint, publisher, bits per weight, prompt and
  generated tokens, and active parameters for MoE only (`AGENTS.md`).
- Plain academic register: no em dashes, no slogans, no rhetorical questions (`style_check.py`).
- Confident but never beyond the evidence. Problems found by inspection are credited to the
  author; their fixes are credited to the harness.

## 7. Resume on the Mac

```bash
cd ~/Documents/GitHub/mlx-model-bench
```
```bash
git fetch origin && git switch paper/aaai27-b2 && git pull
```
```bash
python3 -m unittest discover -s tests && python3 paper/aaai27-b2/style_check.py
```
```bash
open paper/aaai27-b2/preview/main.pdf
```

Optional local tools:
- matplotlib for the figure: `.venv-mlxlm/bin/pip install matplotlib`, or any Python with it.
- LaTeX: `aaai2027.sty` needs pdfLaTeX. Copy `aaai2027.sty` and `aaai2027.bst` from the AAAI-27 Author Kit next to `main.tex`, then run `pdflatex main && bibtex main && pdflatex main && pdflatex main`. TinyTeX works; add `newtx tex-gyre xpatch xstring scalefnt fontaxes natbib caption booktabs` with `tlmgr`. Check `pdffonts preview/main.pdf` shows no Type 3 fonts.

**Prompt to start the new session:**

> Continue the AAAI-27 Bridge B2 short paper. Read `paper/aaai27-b2/HANDOFF.md` first, then
> `AGENTS.md` and `paper/aaai27-b2/EVIDENCE.md`. We are on branch `paper/aaai27-b2`, PR #43.
> The clean speed rerun (`results/replicated/m4-4bit-clean-20261202`) has finished. Do section 5
> step 2: validate, report, and swap the numbers as a separate study. Keep every number traced in
> EVIDENCE.md, style_check.py at 0 hits, run the offline tests, and commit as imaddde867 with no
> tool attribution.
