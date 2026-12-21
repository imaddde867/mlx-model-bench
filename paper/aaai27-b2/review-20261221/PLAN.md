# Historical checks, 2026-12-21

Frozen before #45 measurements at 19fa800d. Finish #44 first. AC, caffeinate, loaded (desktop and OrbStack active), macOS 27.2.1. Unknown historical load cannot be matched. Use the existing environment, the exact revision in each results/M/p0/C-provenance.json and a fresh SHA-256 comparison of every weight. Never replace a local checkpoint. Stop a cell on any hash, P0 or determinism failure. Preserve failed trials and warnings, discard only the designated warm-up. No replacement runs or pooling.

* REPORT §1 and EVIDENCE template, HTTP and arithmetic rows share rapid-mlx Nemotron 4-bit. Legacy rows lack linked provenance and deterministic P0, condition snapshots, current timing/window and memory checks or versioned grading as applicable. Cold was already nonce-busted. Repeat long HTTP cold then intentional cached, greedy 256 cap, template false/true (thinking/conversational), 1+5 each. Check the original P0 omission and explicit false separately. The later manifest cannot prove the identity of the October files.
* COMPARE original in-process decode-short for vendor MiniCPM5 and LFM2.5 lacks snapshots. Repeat in original five-prompt order to preserve warm state. Compare separately to their already instrumented loaded decode-check controls. No attempt to recreate unknown background activity.
* REPORT arithmetic and JSON ceiling share 12 P3 files. Regrade saved responses once with the historical and current checker and last-number diagnostic separately. Repeat both unversioned Nemotron P3 sets (plain and OptiQ weights in mlx-lm) once, 30 accuracy and eight quality prompts, greedy 256/384. Other versioned task verdicts do not depend on timing. Blind totals and slot bias are human observations, no synthetic rerating. The OptiQ engine allocation failure is a P0 diagnostic requiring the separate 0.7.3 environment. October and December retrieval blocks and the AOB rounds are separate schedules.
* Budget about 5 minutes per decode series, 5 minutes for HTTP, 15 minutes per P3 set plus downloads and P0. Registry templates, no explicit sampling seed, random HTTP nonce except warm. Keep raw logs private. Capture python3 sysinfo.py before and after each series in addition to bench trial snapshots.

Run from root with D=results/review-20261221T0010Z, P=.venv-mlxlm/bin/python. Copy verified provenance into the matching fresh D/M/p0 directory first. In order M=minicpm5-2b, lfm2.5-8b-a1b, nemotron-3.5-bolt, T=4bit, C=mlx-4bit, then Nemotron T=C=optiq-4bit. Only run applicable lines.

```sh
python3 audit_p3_numeric.py --check
caffeinate -dims "$P" run_bench.py --model "$M" --tiers "$T" --phase p0 --evidence "$D" --out "$D"
caffeinate -dims "$P" bench.py --model "$M" --checkpoint "$C" --transport inproc --trials 5 --max-tokens 256 --condition loaded --out "$D" --evidence "$D"
# Plain Nemotron only. phase p2 includes an in-process control before the two HTTP series.
caffeinate -dims "$P" run_bench.py --model "$M" --tiers 4bit --phase p2 --prompts long --trials 5 --max-tokens 256 --condition loaded --out "$D" --evidence "$D"
caffeinate -dims "$P" run_p3.py --model "$M" --checkpoints "$C" --out "$D" --evidence "$D"
```

## Nemotron command detail before download completion

Use the pinned revisions in the two manifests with snapshot_download (JSON, text, model, Jinja and safetensors files only). The original P3 source at 8faf07a confirms template flags and both budgets. Compare P0 defaults on the same plain weights after provenance validation and repeat the original allocation diagnostic on the OptiQ weights in the separate engine environment. Reserve 10 minutes for the diagnostic, with the harness timeout and failure rules. If the engine serves successfully, keep its long-prompt results separate.

```sh
caffeinate -dims "$P" p0_load.py models/rapid-mlx-4bit --max-tokens 24
caffeinate -dims "$P" p0_load.py models/rapid-mlx-4bit --max-tokens 24 --template-kwargs '{"enable_thinking":false}'
caffeinate -dims "$P" run_bench.py --model nemotron-3.5-bolt --tiers optiq-4bit --phase p2-optiq --prompts long --trials 5 --max-tokens 256 --condition loaded --out "$D" --evidence "$D"
```
