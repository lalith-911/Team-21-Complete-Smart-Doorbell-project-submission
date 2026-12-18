# Day 1 Board Runbook (`TEAM = 21`)

> **Important:** Because the sketch defaults in `door_logic.h` are now our **final tuned settings** (`word_hop=5, word_need=3, gest_hop=15, gest_cool=3.0, wake_sum=1.3`), Step 7 (`d1_baseline`) **must** pass the original kit settings explicitly via `--set`.
>
> **Hub vs. No Hub:** Steps 4–7 run **without `--hub`** so board detection, timing, and parity with the twin are measured cleanly. Only Step 8 uses `--hub http://localhost:8000` (after Step 7, with your Assignment 1 server on port 8001 and the hub on port 8000).

You can run the whole sequence automatically via:
```powershell
.\scripts\board_runbook.ps1 -Port COMx
# Or include Step 8 (when A1 + hub are running):
.\scripts\board_runbook.ps1 -Port COMx -WithHub
```

Or run each step manually in PowerShell (replace `COMx` with your port, e.g. `COM5`):

## Step 0: Ensure Day 1 Scene Exists
```powershell
.\.venv\Scripts\python.exe door_scene.py --team 21
```

## Step 1: Board Info
Expect `PONG`, `word_model=ptq8`, `gesture_model=qat8`, and `espnn=yes`:
```powershell
.\.venv\Scripts\python.exe board_link.py --port COMx info
```

## Step 2: Stress Test (2 x 5 min)
Checks that your USB cable, port, and laptop stream two full days without dropping frames (`VALID`):
```powershell
.\.venv\Scripts\python.exe board_check.py --port COMx --team 21 --stress 2
```

## Step 3: Benchmark Placements & Kernels -> `board_check.json`
Runs after `--stress 2` so `board_check.json` ends with the clean placement/kernel benchmark table:
```powershell
.\.venv\Scripts\python.exe board_check.py --port COMx
```

## Step 4: Day 1 Final, Kernel `c` (No Hub) -> `run_21_d1_final_c.json`
```powershell
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL word c"
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL gesture c"
.\.venv\Scripts\python.exe play_scene.py --team 21 --port COMx --tag d1_final_c --note "Day 1 final defaults (wake_sum=1.3), kernel c"
```

## Step 5: Day 1 Final, Kernel `simd` (No Hub) -> `run_21_d1_final_simd.json`
```powershell
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL word simd"
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL gesture simd"
.\.venv\Scripts\python.exe play_scene.py --team 21 --port COMx --tag d1_final_simd --note "Day 1 final defaults (wake_sum=1.3), kernel simd"
```

## Step 6: Day 1 Tuned Without `wake_sum` (`wake_sum=0`), Kernel `c` (No Hub) -> `run_21_d1_tuned.json`
```powershell
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL word c"
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL gesture c"
.\.venv\Scripts\python.exe play_scene.py --team 21 --port COMx --set wake_sum=0 --tag d1_tuned --note "Day 1 tuned settings without wake_sum improvement, kernel c"
```

## Step 7: Day 1 Original Kit Baseline, Kernel `c` (No Hub) -> `run_21_d1_baseline.json`
```powershell
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL word c"
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL gesture c"
.\.venv\Scripts\python.exe play_scene.py --team 21 --port COMx --set word_hop=10 word_thr=0.8 word_need=2 word_cool=1.0 gest_hop=10 gest_thr=0.8 gest_need=2 gest_cool=2.0 awake=6.0 wake_sum=0 --tag d1_baseline --note "Day 1 original kit defaults via --set, kernel c"
```

## Step 8: Separate Hub Run (After Step 7) -> `run_21_d1_hub.json`
Start Terminal 1 (A1 server on 8001) and Terminal 2 (Hub on 8000) per `run_hub.md`, then run:
```powershell
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL word simd"
.\.venv\Scripts\python.exe board_link.py --port COMx send "KERNEL gesture simd"
.\.venv\Scripts\python.exe play_scene.py --team 21 --port COMx --hub http://localhost:8000 --tag d1_hub --note "Day 1 final with hub and A1 battery model"
```

---

## What To Do If...
- **`no PONG`:** Check the `COMx` port (`board_link.py ports`), ensure you are using a **data** USB cable (not charge-only), close Arduino Serial Monitor, verify the sketch was uploaded, and confirm **Tools -> USB CDC On Boot: Enabled**.
- **`RUN INVALID`:** Infrastructure/USB glitch (not your algorithm). Close background programs, check/reseat the USB cable and port, verify with `board_check.py --port COMx --team 21 --stress 2`, and run again.
- **`ERR ... no ESP-NN`:** Your Arduino ESP32 board package is older than 3.x. Upgrade **esp32 by Espressif Systems** to **3.3.3** in Arduino IDE Boards Manager (or stay on `KERNEL ... c`).
- **Board score far below the twin:** Verify you re-uploaded `doorbell_system.ino` after `export_model.py`, check `GET` settings match the twin, and compare kernel `c` first (small differences under `simd` are normal due to integer requantisation rounding).
