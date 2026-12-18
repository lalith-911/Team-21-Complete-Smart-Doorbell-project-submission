# Demo Day Runbook (`TEAM = 21`, 19 December 2026)

## 1. Bring List
- ESP32-S3-DevKitC-1 N16R8 board (already flashed with frozen `doorbell_system.ino`, `word_model.h`, `gesture_model.h`)
- **Data** USB-C cable (tested, not charge-only)
- Laptop + laptop charger
- Printed/PDF copy of `results/FROZEN.md` and `docs/report.md`

---

## 2. Exact PowerShell Startup Commands (3 Terminals)

### Terminal 1: Assignment 1 Battery Server (port 8001)
```powershell
cd c:\Users\Lalithaditya\Desktop\edge_ai_project\assignments\a1
.\.venv\Scripts\uvicorn.exe app.main:app --port 8001
```

### Terminal 2: Home Hub (port 8000)
```powershell
cd c:\Users\Lalithaditya\Desktop\edge_ai_project
$env:A1_URL="http://127.0.0.1:8001"
.\.venv\Scripts\uvicorn.exe hub.app:app --port 8000
```

### 1-Minute Pre-Demo Health Check (Terminal 3)
Make sure Arduino Serial Monitor is **closed**, then run:
```powershell
cd c:\Users\Lalithaditya\Desktop\edge_ai_project
.\.venv\Scripts\python.exe board_link.py --port COM5 info
Invoke-RestMethod -Uri "http://127.0.0.1:8001/health"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
```
Verify: `espnn=yes`, `word_model=ptq8`, `gesture_model=qat8`, A1 `status=ok, team=21`, Hub `ok=true, a1="http://127.0.0.1:8001"`.

---

## 3. Live Demo Commands (Replace `<N>` with Instructor's Day Number)
```powershell
.\.venv\Scripts\python.exe door_scene.py --team 21 --day <N>
.\scripts\play.ps1 -Port COM5 --day <N> --hub http://localhost:8000 --tag demo --note "Live unseen demo day <N>"
```
*(Note: `scripts/play.ps1` automatically sends `PLACE word sram`, `PLACE gesture sram`, `KERNEL word simd`, `KERNEL gesture simd`, the frozen `SET` line with `wake_sum=1.3`, and `GET` before starting `play_scene.py`.)*

---

## 4. What To Say While It Plays
1. **Front door -> Board:** "Our laptop streams 20 ms chunks of 16 kHz audio and 50 Hz 6-axis IMU over USB. Raw sound never leaves the board."
2. **Board (`13%` busy):** "`features.h` extracts 13 MFCCs (`8.9%` CPU), and both `int8` MLPs (`ptq8` word, `qat8` gesture) run in internal SRAM using ESP-NN SIMD (`0.9%` CPU total)."
3. **Detection & Rules:** "`wake_sum=1.3` accumulates 2-run evidence for `wave`/`knock` wake-ups, while `shake` (`urgent`) and `tilt` (`dnd`) keep strict consecutive `argmax` and a 3.0 s shared cooldown."
4. **Hub -> Owner:** "Only ~1.9 KB of detections/actions leave the board per day. The hub counts visitors as `rings_per_day`, queries our Assignment 1 battery model on port 8001, holds `ring`/`message` during DND, and delivers `urgent` immediately."

---

## 5. Recovery If `RUN INVALID`
- An `INVALID` run is a USB/serial infrastructure glitch, not an algorithm failure (you may re-run up to twice).
- **Steps:** Unplug and firmly replug the USB cable, close any other serial/heavy background apps, verify `board_link.py --port COM5 info`, and re-run `.\scripts\play.ps1 -Port COM5 --day <N> --hub http://localhost:8000 --tag demo`.
