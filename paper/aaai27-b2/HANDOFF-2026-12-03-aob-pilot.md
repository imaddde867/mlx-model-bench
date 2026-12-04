# AAAI-27 Bridge B2: handoff for the Mac session (written 2026-12-03, evening Helsinki)

Put this file in the repo at `paper/aaai27-b2/HANDOFF-2026-12-03-aob-pilot.md` and commit it on a branch (not `main`). It supersedes nothing in `paper/aaai27-b2/HANDOFF.md`; it adds what happened today.

## 0. Start here (first 10 minutes)

1. On the MacBook: `cd mlx-model-bench && git switch main && git pull`. Expect `main` at `7e8b798` (PR #43 merge). If it differs, stop and read the log before doing anything.
2. Create a branch: `git switch -c paper/aob-pilot`.
3. Check Docker Desktop is installed and running (`docker info`). AssetOpsBench needs it for CouchDB.
4. Deadline is settled (section 2). On OpenReview, check whether a submission can be edited after it is made.
5. Kickoff prompt for the new session is in section 11.

## 1. Tool choice: Claude Code

Use **Claude Code** in the repo on the Mac. The work is git, Docker, a local model server, Python scripts, LaTeX, tests and a PR: that is Claude Code's job, and the repo already has its own evidence trail (`EVIDENCE.md`, `audit_p3_numeric.py`, CI), which is what reviewers will trust. Claude Science adds recorded notebooks, but a second evidence system would split the record days before the deadline. Do not use it for this pilot.

## 2. Deadline: settled by OpenReview

**OpenReview's venue list (checked by Imad, Dec 3) shows: AAAI 2027 Bridge Bench2Evidence, due 08 Dec 2026, 13:59 Helsinki time (EET).** That is Dec 7 23:59 AoE, matching the venue page. OpenReview enforces this, so it governs. Dhaval's Dec 5 date is superseded (likely written before the extension).

Earlier sources, for the record:

| Source | Date |
|---|---|
| Dhaval Patel's email to Imad ("confirmed by the organizers") | **Dec 5 2026 AoE** = Dec 6, 13:59 Helsinki |
| Venue page bench-to-evidence.github.io | Dec 7 AoE (Dec 1 struck through) |
| AAAI-27 Bridge list page | Dec 1 AoE (stale) |
| OpenReview venue list | **Dec 8, 13:59 Helsinki** (governs) |

**Working rule: submit by Dec 7, 18:00 Helsinki, whatever state the pilot is in** (about 20 hours of buffer before the real close).
Notifications: Dec 13. Early registration rate ends Dec 15. Bridge dates: Feb 16 to 17, 2027, Montréal, in person.

## 3. Current state (verified today, not assumed)

- Repo `imaddde867/mlx-model-bench` is **public**. `main` = `7e8b798` (merge of PR #43). Annotated tag `aaai27-b2-submission` (object `3d94e0e`) points to `7e8b798`.
- `paper/aaai27-b2/preview/main.pdf`: 4 pages including references, title "What Can One Benchmark Support? Evidence Gates for Deploying Local Language Models on 16 GB of Unified Memory", 0 Type 3 fonts, PDF author metadata empty, no name, affiliation or repo link in the text. Benchmark cited as "Anonymous 2026, URL withheld".
- `python3 paper/aaai27-b2/style_check.py`: 0 hits. `python3 -m unittest discover -s tests`: 265 tests OK.
- Name-carrying comments still in source: `main.tex` line 22 (author block) and `references.bib` line 3 (camera-ready mlxbench fields). Fine in the public repo; never upload source to OpenReview.
- References spot-checked against live pages: Patel et al. 2026 CODS retrospective (arXiv 2605.08518) exists and contains r = 0.69 planning, r = -0.13 execution and the top-two swap. Zhu et al. 2025 matches the NeurIPS 2025 Datasets and Benchmarks title ("in Building"; the arXiv title says "for Building", the .bib correctly uses the NeurIPS one). Other entries not re-checked today.
- Full text read end to end: claims are hedged, limitations honest. No text fixes needed for the current version.

## 4. OpenReview account (done today)

- Signed up with `imad.e.elmouss@turkuamk.fi` (institutional domain, skips the up-to-2-week moderation that Gmail triggered). Profile is complete.
- Intended setup: `imad.elmouss.research@gmail.com` added, confirmed and set **Preferred**; turkuamk.fi stays on the profile (OpenReview keeps former institutional emails; it only mails the Preferred one). Verify this is actually done.
- Homepage: `https://imadlab.com` (shows "Imad Eddine El Mouss"; the email link is Cloudflare-obfuscated, readable in a browser). TODO: confirm the email link on imadlab.com points to the research Gmail.
- Career: Research Engineer, Turku University of Applied Sciences, 2026 to present; Undergrad student, Turku UAS, (start year) to 2025.
- Expertise lines entered:
  - LLM evaluation, benchmarking, on-device inference, quantization
  - information extraction, procedural knowledge, knowledge graphs, large language models
  - computer vision, industrial inspection, surface defect detection
  - federated learning, privacy attacks, machine learning security
  - AI agents, human oversight, industrial AI systems
- The wearables paper topic was deliberately left off the public profile.
- Use the research Gmail for every public research identity (ORCID later, arXiv, GitHub public email).

## 5. Decisions taken today (with reasons)

1. **Byline for the submission: anonymous. Camera-ready affiliation: "Independent researcher, Turku, Finland" for now.** Imad confirmed: no CoRe resources, personal hardware (MacBook M4), personal time.
2. **Affiliation may change after Dec 13.** CoRe and Turku UAS value publication counts. The Turku UAS library rule: a publication is reported to the Ministry only if it is related to the author's work at Turku UAS and the affiliation is clearly visible in it. So "Independent researcher" adds zero to CoRe's count. Decision: do **not** ask David now. If accepted, ask him whether he wants it listed under Turku UAS / CoRe and whether CoRe covers registration (draft message in section 9). Ask the Turku UAS library whether a non-archival Bridge paper meets the Ministry criteria. If listed under Turku UAS: code and repo stay Imad's; the paper carries the affiliation.
3. **Money: pay nothing now.** Facts: Bridge-only registration is US$95 regular (on or before Dec 15), $115 by Jan 10, $135 after; student rate $45 needs proof of student status, and Imad is not a student. AAAI virtual registration ($80 early) explicitly excludes Bridges and is not for presenting authors, which contradicts the venue page's remote route. Dhaval's email: Bridge-only registration is required, and there is **no Bridge travel funding**. A presenter needs their own registration. Real cost of attending is flights plus a February hotel in Montréal. Rule: only pay if CoRe pays, or a remote option is confirmed in writing for at most EUR 100.
4. **Title kept** as is (a question title is normal; the no-rhetorical-questions rule is Imad's style rule, not a venue rule).
5. **Anonymity method:** submit the anonymous PDF, no repo link in the paper, repo stays public and untouched, **no public posting about the paper under Imad's name until Dec 13** (no LinkedIn, arXiv, imadlab). On Dec 13, regardless of outcome: restore the name from the commented blocks, post to arXiv as sole author, then announce with arXiv + repo links. Line up an arXiv endorser this week (first-time cs.* submitter).
6. **Scope: full AOB pilot, no safety submission** (Imad's choice over the recommended safety-submit option). Guarded by the cutoffs in section 8.
7. **Hardware rule: all pilot runs on the MacBook only.** The chat was linked to `core-5090-01`, a CoRe workstation. Running paper experiments there would break the personal-hardware claim and the paper's "16 GB Apple M4" setting.

## 6. Why the pilot: Dhaval's email (received by Imad, summarized)

Dhaval Patel (IBM, AOB lead, Bridge organizer and named contact) wrote to Imad about mlx-model-bench, praising the blind quality and performance comparisons under a fixed memory budget, and invited a submission to Bridge B2 "From Agent Benchmarks to Deployment Evidence". The Bridge will examine reliability, safety and human correction effort, including an industrial-maintenance case using recorded AOB runs. He welcomed independent feedback, participation, a mention, and open-source contributions via a GitHub issue on IBM/AssetOpsBench describing workflow and failure modes. He also stated the Dec 5 deadline, the $95/$45 registration and no travel funding. Note: part of it is standard outreach (star request); treat it as real interest in the repo, not a promise of anything.

The current paper only *proposes* applying the ladder to AOB ("This is future work; the present paper reports no agent results"). The pilot turns that into evidence and answers the Bridge's Case 1 question: whether a successful score supports the operational claim, and where an operator would need to check, correct or stop the system.

## 7. Pilot protocol (commit this to the repo BEFORE any scored run)

| Item | Plan |
|---|---|
| Question | Which rungs of the claim–evidence ladder can a local 4-bit agent on AOB support? |
| Hardware | MacBook M4, 16 GB, same machine as the paper |
| AOB version | `IBM/AssetOpsBench` commit `7f1c092` (Nov 30 2026). Pin it. |
| Models | 2 of the already-provenance-recorded 4-bit checkpoints, chosen after a one-scenario tool-call test. A model that cannot produce valid tool calls fails the "runs on the device" rung: report it, do not drop it. |
| Server | `mlx-lm` OpenAI-compatible server; AOB's `src/llm/openai_compat.py` or the litellm backend with a base URL |
| Scenarios | One category from the **mini** profile whose scenarios use the deterministic `static_json` scorer (check `src/evaluation/loader.py`: `scoring_method` defaults to `static_json`; confirm per scenario). 5 to 9 scenarios. Avoid LLM-judge categories. |
| Agent | One AOB agent (start with `plan_execute`; fall back to another only if it cannot use the local endpoint, and record why) |
| Unit of analysis | 3 independent sessions per model, fresh server process each, counterbalanced order |
| Endpoints | (1) AOB score per scenario; (2) executed-tool check: required tools actually called and the answer derived from tool output, not just text; (3) score agreement across sessions; (4) human correction effort per failure, 0 to 3 scale defined in advance, single rater (Imad), stated as a limitation |
| Provenance | weight SHA-256 via the existing harness, AOB commit, CouchDB data version, machine snapshots |
| Decision rule | Fixed in advance: a rung counts only if met in all 3 sessions |
| Paper change | Rewrite "Application to Agent Benchmarks" as a pilot section with one table. Stay within 4 pages including references: cut elsewhere (Related Work and the Recorded Machine Conditions section are the main candidates). Update Table 1's "Agent reliability" row from evidence, not by hand. |

Mini profile (from `benchmarks/scenario_suite/README.md`): CAR 152,157,158,159,165,166,168,191; FCC 303,318,322,324; FMEA 9001,9003,9027; FMSR 902,906,913,914,915; Health 402,409; TSFM 1008,1014,1015,1019; WOSR 10,14,18,21,22,28,36,45,49. Runner: `--scenario-ids <category>_mini`.

AOB setup facts (from `INSTRUCTIONS.md`): `pip install -e .` (or `uv`), CouchDB via `docker compose -f src/couchdb/docker-compose.yaml up -d`, defaults `COUCHDB_URL=http://localhost:5984`, user `admin`, password `password`. MCP servers: iot, utilities, fmsr (needs LLM credentials for generation), wo, tsfm, vibration. Prefer a category that does not need `fmsr` generation or the Stirrup Docker code sandbox.

Memory budget: CouchDB in Docker plus a 4-bit model must fit 16 GB. Record swap use; the harness already warns on it.

## 8. Timeline and hard cutoffs (Helsinki time)

Updated after the OpenReview deadline check (close: Dec 8, 13:59 Helsinki).

1. **Dec 3 evening:** Docker + CouchDB, AOB install, mlx server, start on one scenario. Rest matters too; tomorrow is the poster.
2. **Dec 4:** RSC Finland poster at Åbo Akademi comes first (Imad presents). Evening: finish the one-scenario end-to-end run and commit the protocol. **Cutoff end of Dec 4:** if one scenario does not run cleanly, drop the pilot and polish the current version instead.
3. **Dec 5 to 6:** scored runs (3 sessions per model, unattended where possible), executed-tool checks, correction-effort ratings, section draft, one table.
4. **Dec 7:** integrate, regenerate numbers from committed files, rebuild PDF, `style_check.py` 0 hits, unittest green, `pdffonts | grep -c "Type 3"` = 0, page count 4, anonymity grep (name, imaddde867, turku, github.com/imaddde867), one full read. **Cutoff 18:00: submit, whatever state.** If the pilot is incomplete, submit the current `main` PDF.

## 9. Draft message to David (send only after Dec 13, only if accepted)

> Hi David,
>
> On my own time I wrote a short paper on evidence standards for benchmarking local LLMs on constrained hardware, built on my open-source benchmark. It was accepted at an AAAI-27 Bridge program (Montréal, Feb 16 to 17).
>
> Would you like it listed under Turku UAS / CoRe so it counts toward our publication output? If so, could CoRe cover the registration (US$95 Bridge-only rate before Dec 15)? The bridge requires in-person presentation, so I'd also like to discuss whether attending is possible.
>
> Imad

(Adjust wording to the actual decision. Dec 15 is two days after notification, so send it Dec 13.)

## 10. Rules that still apply

- Commits: author and committer `imaddde867 <63160938+imaddde867@users.noreply.github.com>`. No co-author or tool-attribution lines. Edit on a branch, merge through a PR, never push `main`.
- After any edit: `python3 paper/aaai27-b2/style_check.py` (0 hits) and `python3 -m unittest discover -s tests`. Rebuild with pdfLaTeX (`pdflatex main && bibtex main && pdflatex main && pdflatex main`), kit files `aaai2027.sty` / `aaai2027.bst` from https://aaai.org/authorkit27/ copied into `paper/aaai27-b2/` and not committed.
- After the final merge, move the tag: `git tag -fa aaai27-b2-submission -m "AAAI-27 Bridge B2 submission" && git push -f origin aaai27-b2-submission`.
- Every new number must map to a committed file and get an entry in `paper/aaai27-b2/EVIDENCE.md`; extend `audit_p3_numeric.py` if it checks the new table.
- Writing style: no em dashes; measured numbers over adjectives.

## 11. Kickoff prompt for the new Claude Code session

> Read `paper/aaai27-b2/HANDOFF-2026-12-03-aob-pilot.md`, then `paper/aaai27-b2/HANDOFF.md`, `README.md` and `EVIDENCE.md` in that folder. Verify repo state yourself (`git log -1`, tag, tests) before stating it. Then do section 0, and start section 7 setup: clone IBM/AssetOpsBench at 7f1c092 outside this repo, bring up CouchDB, and pick the mini category with deterministic scoring. Draft the pilot protocol file and show it to me before any scored run. Respect the cutoffs in section 8 (OpenReview closes Dec 8, 13:59 Helsinki; we submit by Dec 7, 18:00).

## 12. Open items after submission

- Dec 13: arXiv under Imad's name (endorser needed), then public post. Optional GitHub issue on IBM/AssetOpsBench with the pilot's workflow and failure modes (Dhaval asked for this; it is attributable visibility).
- Email the bridge contacts (Vedant Khandelwal vedantk@ibm.com, Dhaval Patel pateldha@us.ibm.com): "I can't travel. If the paper is accepted, is there a way for it to be presented, or should I switch to a remote statement of interest? Which registration covers remote participation in the Bridge?"
- Ask the Turku UAS library whether a non-archival Bridge paper meets the Ministry publication criteria.
- The 2ndBrain vault has no record of this paper yet. After submission, ingest it (canonical note, decisions in section 5, money rule, Dec 13 steps) per the vault's CLAUDE.md.
- Create an ORCID with the research Gmail set to public.
