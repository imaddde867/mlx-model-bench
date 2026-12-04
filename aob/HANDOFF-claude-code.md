# Handoff to Claude Code (written 2026-12-04, ~19:15 Helsinki)

Read first: `paper/aaai27-b2/HANDOFF-2026-12-03-aob-pilot.md` (all decisions, deadline,
rules), then `aob/PROTOCOL.md` (pre-registered pilot; frozen except its last section)
and `aob/README.md`.

## Why this handoff
The previous session's shell was a Linux VM: it could edit files but not run MLX or
Docker on the Mac. Claude Code runs natively, so it takes over execution.

## Verified state at handoff
- Branch `paper/aob-pilot`, based on `main` `7e8b798`. Commit `ae63e76` adds the pilot
  kit; the next commit adds the Rust toolchain fix and this file. Not pushed.
- `python3 -m unittest discover -s tests`: 269 OK. `style_check.py`: 0 hits.
- AOB cloned at `~/projects/AssetOpsBench`, detached at `7f1c092`. `uv sync` done
  (litellm 1.94.0 built from source with `RUSTUP_TOOLCHAIN=stable`).
  **Note:** `uv sync` left AOB's `uv.lock` modified. Before any scored run, record
  `git -C ~/projects/AssetOpsBench diff --stat uv.lock` and add one dated line to
  PROTOCOL.md "Changes after the first scored run" (it is pre-run, so it is a setup note, not a deviation).
- CouchDB container `couchdb-couchdb-1` running (OrbStack).
- `.venv-mlxlm` created: Python 3.12.13, `mlx-lm==0.32.2`, `mlx==0.32.4`.
- LFM2.5-8B-A1B mlx-4bit: `model.safetensors` sha256 `3cc15631...aa3a4` matches
  `results/lfm2.5-8b-a1b/p0/mlx-4bit-provenance.json`. The fetch gate had failed only
  because a stale `.incomplete` file from an interrupted first download remained; it was
  moved to `models/_to_delete/` (delete it by hand). `available` is now True.
- MiniCPM5-2B mlx-4bit: **not downloaded yet** (1.43 GB). The network was slow
  (the 4.85 GB file took 47 min; `HF_HUB_DISABLE_XET=1` was used on the retry).

## Do next, in order
1. `git -C ~/projects/AssetOpsBench diff --stat uv.lock`, record as above.
2. `HF_HUB_DISABLE_XET=1 aob/run.sh setup` (resumes; LFM is skipped as present, then
   fetches and sha-gates MiniCPM5, writes `results/aob-pilot/setup.json`).
3. `aob/run.sh smoke`, then read `results/aob-pilot/smoke.json`:
   - `tool_probe.ok` per model, and whether `smoke/<model>/runs/stirrup_no_code_1.json`
     ended `done` with a trajectory containing tool calls.
   - Expect first-run issues around: `mlx_lm.server` tool-call parsing (check
     `server_help` and the probe content), MCP servers starting under `uv run
     stirrup-agent` (fmsr may want credentials; if it blocks startup, restricting
     servers is a protocol change and must be logged), `model` name routing (driver
     sends the local path as the model id).
   - Fix forward in `aob/driver.py` only; do not change endpoints or decision rules.
4. **Gate:** if no clean smoke run by end of 2026-12-04 Helsinki, stop the pilot and
   polish the current paper instead (decision recorded in the handoff).
5. If smoke passes: `aob/run.sh sessions` (36 runs, resumable), `aob/run.sh score`,
   Imad fills `results/aob-pilot/ratings_blind.csv` blind, rerun `python3 aob/analyze.py`.
6. Paper: rewrite "Application to Agent Benchmarks" as the pilot with one table, stay
   at 4 pages incl. references, add every number to `paper/aaai27-b2/EVIDENCE.md`,
   update Table 1's "Agent reliability" row from evidence. Rebuild with pdfLaTeX,
   0 Type 3 fonts, anonymity grep, style check, tests.
7. **Submit by 2026-12-07 18:00 Helsinki** (OpenReview closes Dec 8 13:59 Helsinki),
   whatever the pilot state.

## Building the paper PDF
The PDF builds only with the TinyTeX pdflatex: `/Library/TeX/texbin/pdflatex` fails with
`mktexfmt: No such file or directory`. Copy `aaai2027.sty` and `aaai2027.bst` from the
AAAI-27 Author Kit (https://aaai.org/authorkit27/) into `paper/aaai27-b2/` (never commit
them), then:
```
cd paper/aaai27-b2 && export PATH=$HOME/Library/TinyTeX/bin/universal-darwin:$PATH && \
pdflatex -interaction=nonstopmode -output-directory=preview main && \
(cd preview && BIBINPUTS=.. BSTINPUTS=.. bibtex main) && \
pdflatex -interaction=nonstopmode -output-directory=preview main && \
pdflatex -interaction=nonstopmode -output-directory=preview main && \
pdfinfo preview/main.pdf | grep Pages && pdffonts preview/main.pdf | grep -c "Type 3"
```

## Rules
- Mac only for runs. Commits as `imaddde867 <63160938+imaddde867@users.noreply.github.com>`,
  no co-author or tool-attribution lines. Branch + PR, never push `main`.
- Do not post anything under Imad's name about the paper before Dec 13.
- After Dec 13 (if done): GitHub issue on IBM/AssetOpsBench with the workflow and
  failure modes (Dhaval Patel replied 2026-12-03 welcoming the findings and an issue).

## Kickoff prompt
> Read aob/HANDOFF-claude-code.md and follow "Do next" in order. Verify state yourself
> before stating it. Show me smoke.json results before starting scored sessions.
