# Team 21 — The Complete Smart Doorbell (AI255TBD Edge AI)

**Team 21** · Members: Hadi (Ears & Word Model), Lalithaditya (Gestures & Door Logic), Affaan (Placement, Kernels & Cost Breakdown), Subodh (Hub, Evaluation & Responsible AI)  
**Hardware:** ESP32-S3-DevKitC-1 N16R8 (240 MHz, OPI PSRAM, ESP-NN SIMD)

## What the System Does
Our smart doorbell combines all four course assignments into a single offline USB-streamed edge AI system. The laptop streams 16 kHz audio and 50 Hz 6-axis IMU motion in 20 ms chunks to the ESP32-S3, where `features.h` extracts 13 HTK MFCCs (`8.89%` CPU) and `mlp.h` runs two `int8` MLPs (`ptq8` word and `qat8` gesture) in internal SRAM with ESP-NN SIMD (`0.90%` CPU combined). A sliding-window `Detector` and `Door` state machine in `door_logic.h` use 2-run probability accumulation (`wake_sum=1.3`) for `wave`/`knock` wake-ups and strict consecutive `argmax` with a 3.0 s shared cooldown for `urgent` and `dnd`. Only compact detections and decisions (`1,928 B/day`, never raw audio) leave the board to the local FastAPI hub, which queries our Assignment 1 `BatteryNet` server for `days_left`, enforces Do Not Disturb, and formats a guarded template reply.

## Folder Map
- `doorbell_system/` — Frozen ESP32-S3 Arduino sketch (`doorbell_system.ino`, `door_logic.h`, `mlp.h`, `features.h`, `word_model.h`, `gesture_model.h`)
- `hub/` — Local home hub (`app.py`, `reply.py`)
- `assignments/a1/` — Assignment 1 `BatteryNet` FastAPI server (`app/main.py`, `model/model.pt`, `model/config.json`)
- `project_models.ipynb`, `model_word.npz`, `model_gesture.npz` — Training, custom 5-function quantiser, and exported `int8` models
- `scripts/` — `board_runbook.ps1`, `play.ps1` (auto-applies `PLACE sram`, `KERNEL simd`, `SET`, `GET`)
- `tests/` — `test_logic_parity.py` (C++ vs. Python twin), `test_reply.py`
- `docs/` — `report.md`, `cost_breakdown.md`, `ARCHITECTURE.md`, `DEMO_RUNBOOK.md`, `VIVA.md`, `ENV_NOTES.md`, `model_choice.md`, `tuning_day1.md`
- `results/` — `FROZEN.md` (SHA-256 hashes), `day2.md`, `settings_final.json`
- `run_21_*.json`, `board_check.json` — Measured hardware logs

## How to Run the Demo (3 PowerShell Terminals)
1. **Terminal 1 (A1 battery server, port 8001):**
   ```powershell
   cd assignments\a1
   .\.venv\Scripts\uvicorn.exe app.main:app --port 8001
   ```
2. **Terminal 2 (Home hub, port 8000):**
   ```powershell
   $env:A1_URL="http://127.0.0.1:8001"
   .\.venv\Scripts\uvicorn.exe hub.app:app --port 8000
   ```
3. **Terminal 3 (Play unseen day `<N>` on `COM5`):**
   ```powershell
   .\.venv\Scripts\python.exe door_scene.py --team 21 --day <N>
   .\scripts\play.ps1 -Port COM5 --day <N> --hub http://localhost:8000 --tag demo
   ```

## Final Frozen Settings
`PLACE word sram`, `PLACE gesture sram`, `KERNEL word simd`, `KERNEL gesture simd`
```
SET word_hop=5 word_thr=0.8 word_need=3 word_cool=1.0 gest_hop=15 gest_thr=0.8 gest_need=2 gest_cool=3.0 awake=6.0 wake_sum=1.3
```

## Results Summary (Day 1 & Day 2, Board & Twin)
| Day | Configuration | Actions Recall | Precision | False wakes/h | Urgent (ok/false) | DND (ok/false) | Avg delay |
|---|---|---:|---:|---:|---:|---:|---:|
| **Day 1** | **Baseline** (original kit, `flash+c`) | 0.82 (32/39) | 0.84 | 48.0 | 3/4 (1) | 1/2 (0) | 0.577 s |
| **Day 1** | **Tuned (`wake_sum=0`)** (`flash+c`) | 0.90 (35/39) | 1.00 | 0.0 | 4/4 (0) | 2/2 (0) | 0.776 s |
| **Day 1** | **Final (`wake_sum=1.3`)** (`sram+simd`) | **0.95 (37/39)** | **1.00** | **0.0** | **4/4 (0)** | **2/2 (0)** | **0.713 s** |
| **Day 2** | **Baseline** (original kit, `flash+c`) | 0.80 (32/40) | 0.91 | 36.0 | 2/4 (0) | 3/3 (0) | 0.458 s |
| **Day 2** | **Tuned (`wake_sum=0`)** (`sram+simd`) | 0.75 (30/40) | 0.97 | 0.0 | 3/4 (0) | 3/3 (1) | 0.633 s |
| **Day 2** | **Final (`wake_sum=1.3`)** (`sram+simd`) | **0.85 (34/40)** | **0.97** | **0.0** | **3/4 (0)** | **3/3 (1)** | **0.603 s** |
