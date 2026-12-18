# LLM Log (`LLM_LOG.md`)

## Entry 1 — Project Setup, Architecture Trace, A1 Check, and Model Choice Grid
- **What we asked:**
  1. Explain the `edge_ai_project` codebase and help draft `docs/ARCHITECTURE.md` (visitor trace, detector/door rules, bytes in/out, placement/kernels, fragile/version-sensitive notes).
  2. Help set up a Python 3.11–3.13 virtual environment, install `requirements.txt` (logging any differences in `docs/ENV_NOTES.md`), and draft `run_hub.md`.
  3. Help extract the team's five quantiser functions from Assignment 3/4 (`doorbell_gesture.ipynb`) into `project_models.ipynb` (`TEAM = 21`), run the grid of `float` vs `PTQ` vs `QAT` (8, 6, 4, 2 bits) for both models, and record the measured accuracies and sizes in `docs/model_choice.md`.
- **How the LLM assisted:**
  - Explained the end-to-end architecture and drafted `docs/ARCHITECTURE.md`, `docs/ENV_NOTES.md`, and `run_hub.md` for team review.
  - Assisted in creating `.venv` (Python 3.13.1), installing `requirements.txt`, transferring the team's existing five quantiser functions into `project_models.ipynb`, and tabulating the grid experiment outputs in `docs/model_choice.md` (the team chose `ptq` 8-bit for word and `qat` 8-bit for gesture based on the measured held-out accuracies and Assignment 3/4 results).
- **Errors interpreted / fixed:**
  - `assignments/` and the Assignment 1 repo were not yet present on disk, so the A1 server could not be verified yet.
  - Interpreted a PowerShell quoting error on an inline `python -c` command and used a temporary script instead.

## Entry 2 — Day 1 Twin Baseline, Mistake Analysis, Probability Plots, and Grid Search
- **What we asked:**
  - Run `door_scene.py --team 21` and baseline `doorbell_twin.py`, save `score_scene.py` output to `results/twin_day1_baseline.txt`, help analyse missed wake-ups and probability distributions near true/false events, run a Day 1 parameter sweep, and document the team's chosen operating point in `docs/tuning_day1.md`.
- **How the LLM assisted:**
  - Assisted in running the baseline twin (`0.82` recall, `0.84` precision, `48.0` false wakes/h), plotting `docs/twin_day1_probs.png`, and running the Day 1 parameter sweep scripts so the team could compare precision/recall trade-offs and choose `word_hop=5, word_thr=0.8, word_need=3, word_cool=1.0, gest_hop=15, gest_thr=0.8, gest_need=2, gest_cool=2.5, awake=6.0`.
- **Errors interpreted / fixed:**
  - Interpreted `ModuleNotFoundError: No module named 'doorbell_twin'` when running a scratch analysis script and resolved it by setting `PYTHONPATH=.`.

## Entry 3 — Day 1 Miss Diagnostics, Robustness, Persistence Check, and Per-Class Gesture Settings
- **What we asked:**
  - Help inspect the 4 remaining Day 1 misses, run a neighbour sensitivity sweep and two-half split, clarify `SET` reboot persistence in `doorbell_system.ino`, and assist in adding and testing per-class gesture settings (`gest_thr_wake`, `gest_need_wake`, `gest_thr_urgent`, `gest_need_urgent`, `gest_thr_dnd`, `gest_need_dnd`) in `door_logic.h` and `doorbell_twin.py`.
- **How the LLM assisted:**
  - Helped trace why the 4 misses occurred (`14.751s` and `189.714s` knocks had only 1 frame `>= 0.80`, leaving `Door` asleep for the two commands that followed) and clarified that `Settings S` lives in RAM and does not persist across reboots.
  - Assisted with editing `door_logic.h`, `doorbell_system.ino` (`GET`/`INFO`), and `doorbell_twin.py`, and running the Day 1 before/after comparison.
- **Errors interpreted / fixed:**
  - Interpreted PowerShell inline-quote stripping and moved the comparison to a script file; noted that `gest_need_wake=1` (`0.974` recall) introduced `12.0/h` false wake-ups and `1/2` `dnd`, motivating probability averaging as the next candidate.

## Entry 4 — Shared-Cooldown Hypothesis, Candidate C (Per-Class Cooldown), and Candidate D (`wake_sum`)
- **What we asked:**
  - Check our hypothesis on why Option B lost `dnd` (`2/2 -> 1/2`), compare `knock` recall across `float`, `PTQ-8`, and `QAT-8` gesture models, and assist in implementing and evaluating per-class cooldown (Candidate C) and 2-run probability accumulation `wake_sum` (Candidate D) in `door_logic.h` and `doorbell_twin.py`.
- **How the LLM assisted:**
  - Confirmed the team's shared-cooldown hypothesis at `227.258 s` (false `knock` at `227.30 s` blocked `tilt` at `227.90–228.50 s`) and verified `7/10` standalone `knock` recall across all three gesture models.
  - Assisted in adding `gest_cool_per_class` and `wake_sum` to `door_logic.h`, `doorbell_system.ino`, and `doorbell_twin.py` and running the Day 1 evaluation tables so the team could reject Candidate C and choose `wake_sum=1.3` (`37/39` actions, `0.0` false wakes/h).
- **Errors interpreted / fixed:**
  - Observed that enabling `gest_cool_per_class=1` removed cross-class suppression and caused `36.0/h` false wake-ups (and `1` false `urgent` in B+C), confirming shared `lastFire` should be kept.

## Entry 5 — Finalise Day 1 Defaults, C++ Parity Check, and Sketch Export
- **What we asked:**
  - Help set the team's final Day 1 settings as defaults in `door_logic.h` and `doorbell_twin.py`, verify baseline (`32/39`), tuned (`35/39`), and final (`37/39`) on Day 1, and write a `g++` C++ vs. Python parity check (`tests/test_logic_parity.py`).
- **How the LLM assisted:**
  - Assisted in updating the default structs, writing `tests/test_logic_parity.py` (confirming `44/44` events and `37/37` actions match between `door_logic.h` and `doorbell_twin.py`), and running `export_model.py` for the team's Arduino IDE upload.
- **Errors interpreted / fixed:**
  - Corrected the `docs/tuning_day1.md` description of `wake_sum` sensitivity to accurately state that `1.3–1.4` give `37/39` while `1.2` (`39/39`) is one step from the `1.1` false-wake-up cliff.

## Entry 6 — A1 Server Check & Day 1 Board Runbook
- **What we asked:**
  - Clarify CLI flags for `board_link.py`, `board_check.py`, and `play_scene.py`, and help draft `scripts/board_runbook.ps1`, `docs/BOARD_RUNBOOK.md`, and `run_hub.md`.
- **How the LLM assisted:**
  - Checked `--help` outputs for the kit scripts and drafted the ordered Day 1 board runbook and troubleshooting guide (`no PONG`, `RUN INVALID`, `ERR ... no ESP-NN`, twin vs. board mismatch).
- **Errors interpreted / fixed:**
  - Noted that the A1 folder path was still a placeholder, so A1 `/predict` testing was deferred until the zip was provided.

## Entry 7 — Day 1 Hardware Stress Test & Board Runs (`COM5`)
- **What we asked:**
  - Help execute the ordered Day 1 hardware runs on `COM5` (`--stress 2`, `d1_final_c`, `d1_final_sramsimd`, `d1_tuned`, `d1_baseline`), restore `sram + simd`, and summarise the measured results.
- **How the LLM assisted:**
  - Ran the hardware scripts as directed, verified all runs were `VALID`, helped compare `twin` vs. `d1_final_c` (explaining the 1 ms `(uint32_t)(t * 1000)` truncation difference at `260.3 s`), and tabulated the measured `sram + simd` cost breakdown (`13.02%` busy, `10,170,013 B` in, `1,928 B` out).
- **Errors interpreted / fixed:**
  - Moved an inline comparison to a scratch script to avoid PowerShell quote stripping.

## Entry 8 — Assignment 1 Server, Hub Reply Improvement, and `d1_hub` Board Run (`COM5`)
- **What we asked:**
  - Help extract `assignments/edge-ai-assignment1-team21-main.zip` into `assignments/a1/`, set up a separate `.venv`, test `/health` and `/predict`, review `hub/app.py` and `hub/reply.py`, improve `hub/reply.py` templates + `tests/test_reply.py`, and run `d1_hub` on `COM5`.
- **How the LLM assisted:**
  - Assisted with extracting A1, testing `/predict` across `rings_per_day = 0, 5, 12, 30` (`133.19 -> 36.09` days), updating `hub/reply.py` and `tests/test_reply.py` (12/12 passing), and running `d1_hub` (`VALID`, `37/39` actions, `1022 ms` avg reply latency).
- **Errors interpreted / fixed:**
  - Found that `hub/app.py` did not pass `dnd=STATE["dnd"]` to `make_reply()`, preventing `urgent` replies from noting when DND was active; added that argument.

## Entry 9 — Hub Grammar Fix, Freeze (`results/FROZEN.md`), and Day 2 Evaluation
- **What we asked:**
  - Fix `"1 visitors today"` -> `"1 visitor today"` in `hub/reply.py`, record frozen SHA-256 hashes in `results/FROZEN.md`, create `scripts/play.ps1`, and run Day 2 unchanged (`d2_baseline`, `d2_tuned`, `d2_final`) on twin and `COM5`.
- **How the LLM assisted:**
  - Assisted with the `hub/reply.py` grammar fix, SHA-256 hashing, `scripts/play.ps1`, running Day 2 on twin and board (`VALID`, `d2_final` `34/40` actions, `0.0` false wakes/h, `1203 ms` avg hub latency), and documenting the Day 2 errors in `results/day2.md`.
- **Errors interpreted / fixed:**
  - Restarted the `hub` server after editing `hub/reply.py` so `d2_final` used the updated `"1 visitor today"` template.

## Entry 10 — Final Documentation Pack
- **What we asked:**
  - Help compile `docs/cost_breakdown.md`, `docs/report.md`, `docs/DEMO_RUNBOOK.md`, `docs/VIVA.md`, `docs/GITHUB_CHECKLIST.md`, and `.gitignore` from our measured run files and ESP32-S3 datasheet values.
- **How the LLM assisted:**
  - Looked up ESP32-S3 Modem-sleep datasheet currents (`28 mA` idle / `32 mA` active at 240 MHz, radios off, 3.3 V) and helped format the team's measured metrics, Day 1 vs. Day 2 `days_left` explanation, Responsible AI answers, and 85 viva Q&As into the documentation files.
- **Errors interpreted / fixed:**
  - Nothing broken; all values cross-checked against `run_21_*.json` and `board_check.json`.

## Entry 11 — Final Verification, PDF Export, and Day 7 Dress Rehearsal (`COM5`)
- **What we asked:**
  - Verify `board_check.json`, SHA-256 hashes, report cross-checks, energy idle-dominance wording, PDF export, `tests/test_reply.py` + `tests/test_logic_parity.py`, Day 7 dress rehearsal on `COM5`, and GitHub checklist.
- **How the LLM assisted:**
  - Ran the verification checks, exported `docs/report.pdf` via Microsoft Edge headless, and ran the Day 7 rehearsal (`VALID`, `32/35` actions, `100%` precision, `0.0` false wakes/h, `1052 ms` avg hub latency).
- **Errors interpreted / fixed:**
  - Replaced KaTeX `$...$` syntax in `docs/report.md` with plain text/backticks so `mistune` + Edge rendered the PDF cleanly without literal `$` tokens.

## Entry 12 — Final Submission Prep
- **What we asked:**
  - Export `Team21_LALITHADITYA_K_Project_Report.pdf`, write root `README.md`, run `git init` and `git status`, scan for secrets/personal paths/`[TODO]`s/files > 50 MB, and provide push commands and a private-browser checklist.
- **How the LLM assisted:**
  - Exported the PDF, drafted `README.md`, ran `git status` and the security/size scan (`40.18 MB`, `0` files > 50 MB, `0` secret tokens), and listed remaining `[TODO]` placeholders.
- **Errors interpreted / fixed:**
  - Nothing broken.

## Entry 13 — Fill Team Member Names & Re-Export Final PDF
- **What we asked:**
  - Replace the four `[TODO: Member N Name]` placeholders in `docs/report.md` and `README.md` with Hadi, Lalithaditya, Affaan, Subodh, re-export `Team21_LALITHADITYA_K_Project_Report.pdf`, and verify no `[TODO]` remains.
- **How the LLM assisted:**
  - Updated both files, re-exported the 5-page PDF, and confirmed `0` `[TODO]`s in deliverable files.
- **Errors interpreted / fixed:**
  - Nothing broken.

## Entry 14 — Refine LLM Usage Summary & Log Wording
- **What we asked:**
  - Update the LLM Usage Summary bullet in `docs/report.md` Section 6 (leaving Sections 1–5 and Who Did What untouched), refine `LLM_LOG.md` so it accurately reflects conceptual explanations, error interpretation, and assistance without overstating autonomous LLM ownership, and re-export `Team21_LALITHADITYA_K_Project_Report.pdf`.
- **How the LLM assisted:**
  - Applied the requested wording in `docs/report.md`, refined `LLM_LOG.md`, and re-exported the PDF.
- **Errors interpreted / fixed:**
  - Nothing broken.
