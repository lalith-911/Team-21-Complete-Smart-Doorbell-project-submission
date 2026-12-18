# GitHub Submission Checklist (`TEAM = 21`)

Verify all required items are committed and pushed (with `.venv/` excluded by `.gitignore`):

- [ ] [project_models.ipynb](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/project_models.ipynb) (executed with all cell outputs saved)
- [ ] [model_word.npz](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/model_word.npz) and [model_gesture.npz](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/model_gesture.npz)
- [ ] `doorbell_system/` sketch **exactly as uploaded** (`doorbell_system.ino`, `door_logic.h`, `mlp.h`, `features.h`, `word_model.h`, `gesture_model.h`) — SHA-256 hashes match [results/FROZEN.md](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/results/FROZEN.md)
- [ ] `hub/` (`app.py`, `reply.py`)
- [ ] All `run_21_*.json` files (`run_21_d1_final_c.json`, `run_21_d1_final_sramsimd.json`, `run_21_d1_tuned.json`, `run_21_d1_baseline.json`, `run_21_d1_hub.json`, `run_21_day2_d2_baseline.json`, `run_21_day2_d2_tuned.json`, `run_21_day2_d2_final.json`)
- [ ] [board_check.json](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/board_check.json)
- [ ] `docs/` (`ARCHITECTURE.md`, `ENV_NOTES.md`, `model_choice.md`, `tuning_day1.md`, `BOARD_RUNBOOK.md`, `cost_breakdown.md`, `report.md`, `DEMO_RUNBOOK.md`, `VIVA.md`, `GITHUB_CHECKLIST.md`)
- [ ] `results/` (`FROZEN.md`, `day2.md`, `settings_final.json`, `twin_day1_baseline.txt`, `twin_21_day2_*.json`)
- [ ] `scripts/` (`board_runbook.ps1`, `play.ps1`)
- [ ] `tests/` (`test_logic_parity.py`, `test_reply.py`)
- [ ] `assignments/a1/` (source + `model/model.pt` + `model/config.json`, **without** `assignments/a1/.venv/`)
- [ ] [LLM_LOG.md](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/LLM_LOG.md) and [run_hub.md](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/run_hub.md)
- [ ] `.gitignore` (excludes `.venv/` folders, `__pycache__/`, `*.pyc`, temporary zip extracts; keeps `speech_pool.npz` since it is part of the kit)
