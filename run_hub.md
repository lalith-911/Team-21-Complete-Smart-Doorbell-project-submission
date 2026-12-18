# Running the Hub and Doorbell (Windows PowerShell)

Open **3 separate PowerShell terminals** (make sure Arduino Serial Monitor is closed so `COM5` is free).

## Terminal 1: Assignment 1 Battery Server (port 8001)
Keep this terminal open while running the hub:
```powershell
cd c:\Users\Lalithaditya\Desktop\edge_ai_project\assignments\a1
.\.venv\Scripts\uvicorn.exe app.main:app --port 8001
```

### Verify `GET /health` and `POST /predict` (optional, from any terminal)
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8001/health"
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8001/predict" -ContentType "application/json" -Body '{"battery_v":3.7,"temp_c":28.0,"rings_per_day":12,"wifi_rssi_dbm":-60,"age_months":8}'
```

## Terminal 2: Home Hub (port 8000)
Keep this terminal open while running `play_scene.py`:
```powershell
cd c:\Users\Lalithaditya\Desktop\edge_ai_project
$env:A1_URL="http://127.0.0.1:8001"
.\.venv\Scripts\uvicorn.exe hub.app:app --port 8000
```
*(Fallback if the A1 server is not running on port 8001: `$env:A1_DIR="c:\Users\Lalithaditya\Desktop\edge_ai_project\assignments\a1"` instead of `A1_URL`.)*

## Terminal 3: Play Scene into the Board (`COM5`)
```powershell
cd c:\Users\Lalithaditya\Desktop\edge_ai_project
.\.venv\Scripts\python.exe play_scene.py --team 21 --port COM5 --hub http://localhost:8000 --tag d1_hub --note "Day 1 frozen sram+simd with A1 battery server and improved hub reply"
```
