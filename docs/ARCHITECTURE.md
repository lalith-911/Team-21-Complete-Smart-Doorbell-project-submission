# Smart Doorbell Architecture (`edge_ai_project`)

Quick reference for Team 21 (4 students, ~10-minute read).

---

## 1. End-to-End Trace of One Visitor

Scenario: A visitor **waves**, then says **"go"** -> board decides **`ring`** -> hub calls Assignment 1 battery model -> owner gets a reply.

1. **Stream 20 ms tick (laptop -> board):** `play_scene.py:main()` packs 320 `int16` audio samples (16 kHz) into frame `'A'` and 6 `int16` IMU axes (50 Hz) into frame `'M'` via `board_link.py:frame()`, writing both over USB serial (`b.s.write(pa + pm)`).
2. **Receive & parse frames (board):** `doorbell_system.ino:cmdStream()` reads bytes, checks `0xA5 0x5A` sync and CRC32 (`crcRaw()`), tracks sequence gaps (`st.missing`), and dispatches `'A'` -> `pushAudio()` and `'M'` -> `pushImu()`.
3. **Wave -> gesture window & inference (board):** `doorbell_system.ino:pushImu()` shifts `gestWin` (100 samples x 6 axes = 600 floats). Every `gest_hop` samples, it calls `runModel(s, gestRun, gestDet, gestWin, 1, t)` -> `mlp.h:mlpRun()` (normalise with `GEST_MU`/`GEST_SD`, quantise to `int8`, run hidden layers with `c`/`ansi`/`simd`, requantise, softmax).
4. **Gesture detection -> `"visitor"` action (board):** Inside `runModel()`, `door_logic.h:Detector::step()` picks `"wave"` (class 1) when `p[k] >= gest_thr` for `gest_need` consecutive runs and `gest_cool` has elapsed. Then `door_logic.h:Door::onGesture()` sees `g == 1` (`wave`), sets `awakeUntil = t + S.awake` (default 6.0 s), and returns `A_VISITOR` (`"visitor"`).
5. **Send detection & action (board -> laptop):** `runModel()` calls `doorbell_system.ino:sendFrame()` to emit `'V'` (14-byte payload) for the `"wave"` detection and `'C'` (7-byte payload) for the `"visitor"` action.
6. **Visitor says `"go"` -> MFCC & word inference (board):** `doorbell_system.ino:pushAudio()` buffers 480 samples (30 ms window, 320-sample / 20 ms hop), computes 13 MFCCs via `features.h:FeaturePipeline::compute()`, and shifts `wordWin` (49 frames x 13 = 637 floats). Every `word_hop` frames, `runModel(s, wordRun, wordDet, wordWin, 0, t)` runs `mlpRun()` on `WORD_MODEL`.
7. **Word detection -> `"ring"` action (board):** `Detector::step()` confirms `"go"` (class 3). `Door::onWord()` checks `t <= awakeUntil + 1e-3f`, maps `w == 3` to `A_RING` (`"ring"`), and resets `awakeUntil = -1.0f` (one command, then sleep). `sendFrame()` sends `'V'` and `'C'`.
8. **Hub & Assignment 1 call (laptop):** `play_scene.py:reader()` unpacks `'C'` and puts the action into `hubq`. `hub_worker()` sends `POST /event` to `hub/app.py:event()`. The hub increments `STATE["counts"]["ring"]`, builds `reading` with `rings_per_day = STATE["visitors"]`, and calls `hub/app.py:battery_days(reading)` -> `POST http://127.0.0.1:8001/predict` (Assignment 1 server) or loads `A1_DIR` locally.
9. **Owner reply:** `hub/app.py:event()` calls `hub/reply.py:make_reply()`, which queries local Ollama (`HUB_LM`, default `qwen2.5:0.5b`, 5 s timeout, 60 s backoff) or falls back to `TEMPLATES["ring"]` + battery days left. `play_scene.py` prints the reply and logs latency.

---

## 2. Detector Settings & Door Rules (`doorbell_system/door_logic.h`)

### Detector Settings (tunable at runtime via `SET name=value`)
| Setting | Default | What it does |
|---|---|---|
| `word_hop` / `gest_hop` | `10` / `10` | Run the model every N frames/samples (1 frame or sample = 20 ms, so `10` = every 200 ms, 5 runs/s). |
| `word_thr` / `gest_thr` | `0.80` / `0.80` | Minimum softmax probability to accept a non-ignored class. |
| `word_need` / `gest_need` | `2` / `2` | Consecutive model runs that must predict the *same* class above `thr` before firing. |
| `word_cool` / `gest_cool` | `1.0` / `2.0` | Minimum seconds between two detections of the same detector (1 ms float tolerance). |
| `awake` | `6.0` | Seconds the door stays awake after a `wave` or `knock`. |

Ignored background classes (`ignoreA`, `ignoreB`): `_unknown` (4) and `_silence` (5) for words; `idle` (0) for gestures. Any ignored or below-`thr` output resets `run = 0`.

### Door Rules (`Door::onWord`, `Door::onGesture`)
- **`wave` (1) or `knock` (4):** Wakes the door (`awakeUntil = t + S.awake`) and emits **`visitor`**.
- **`tilt` (5):** Always emits **`dnd`** (hub toggles Do Not Disturb; while ON, `ring` and `message` are held, `urgent` still notifies).
- **While awake (`t <= awakeUntil + 1e-3f`):**
  - Word `"go"` (3) -> **`ring`**
  - Word `"on"` (0) or gesture `circle` (2) -> **`message`**
  - Word `"off"` (1) or `"stop"` (2) -> **`cancel`**
  - Gesture `shake` (3) -> **`urgent`**
  - Any valid command resets `awakeUntil = -1.0f` (one command per wake-up).
- **While asleep:** Command words and `circle`/`shake` are ignored (`A_NONE`).

---

## 3. Exact Bytes Entering and Leaving the Board

### Entering the Board (Laptop -> Board)
- **Text commands** (newline-terminated ASCII): `PING`, `INFO`, `GET`, `SET ...`, `PLACE ...`, `KERNEL ...`, `BENCH ...`, `STREAM`.
- **Binary frames** (`A5 5A | type(1) | seq(u32) | len(u16) | payload | crc32(u32)` = 13 B overhead + payload):
  - `'A'` (audio, every 20 ms): 320 x `int16` = **640 B** payload (653 B/frame).
  - `'M'` (motion, every 20 ms): 6 x `int16` = **12 B** payload (25 B/frame).
  - `'E'` (end of stream): **0 B** payload (13 B frame).

### Leaving the Board (Board -> Laptop)
- **Text responses:** `PONG`, `INFO ...`, `SETTINGS ...`, `OK ...`, `ERR ...`, `BENCH ...`, `READY ...`.
- **Binary frames** (`B5 5B | type(1) | seq(u32) | len(u16) | payload | crc32(u32)` = 13 B overhead + payload):
  - `'V'` (detection): **14 B** payload (`t_ms u32, kind u8, class u8, prob f32, model_us u32`) -> **27 B/frame**.
  - `'C'` (action): **7 B** payload (`t_ms u32, action u8, kind u8, class u8`) -> **20 B/frame**.
  - `'S'` (end-of-stream summary): ASCII `key=value` stats string + 13 B header/CRC.
- **Never leaves the board:** Raw audio samples, MFCCs, or raw IMU samples.

---

## 4. Model Placement & Kernels (`doorbell_system/mlp.h`)

- **Placement (`PLACE word|gesture flash|sram|psram`):**
  - `flash`: Default. Weights/biases stay in Flash (`static const` arrays in `word_model.h` / `gesture_model.h`), read through the CPU cache. Slowest on cache miss, uses 0 heap RAM.
  - `sram`: Copies weights & biases into internal 8-bit capable SRAM (`MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT`, 16-byte aligned). Fastest access, limited free SRAM.
  - `psram`: Copies weights & biases into external OPI PSRAM (`MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT`). Large capacity, slower than SRAM (cache-dependent).
  - *Note:* Runtime activation buffers `bufA`/`bufB` (`MLP_MAX_WIDTH = 1024`) and input windows (`wordWin`, `gestWin`) always live in internal SRAM.
- **Kernels (`KERNEL word|gesture c|ansi|simd`):**
  - `c`: Plain C++ nested loop (`int32` MAC + float requantise). Works for both `float` and `int8`, matches `doorbell_twin.py` closely.
  - `ansi`: ESP-NN portable C implementation (`esp_nn_fully_connected_s8_ansi`) for `int8` hidden layers (integer `qMult`/`qShift` requantisation).
  - `simd`: ESP-NN ESP32-S3 PIE/SIMD vectorised implementation (`esp_nn_fully_connected_s8_esp32s3`) for `int8` hidden layers. Fastest; slight rounding differences vs `c` are normal.

---

## 5. Fragile / Version-Sensitive Parts of the Kit

- **Python `requirements.txt` pins:** `numpy==2.5.3`, `torch==2.15.0`, `fastapi==0.162.2`, `uvicorn==0.54.0`, `requests==2.34.2`, `matplotlib==3.11.2`, `pydantic==2.13.5` are future/strict pins that may not exist on PyPI for a given Python/OS; install nearest compatible versions and document in `docs/ENV_NOTES.md`.
- **Arduino ESP32 Core & ESP-NN:** Requires **esp32 by Espressif Systems 3.x** (tested `3.3.3`) with `USB CDC On Boot: Enabled` and `PSRAM: OPI PSRAM`. Older 2.x cores lack `esp_nn.h` (`HAVE_ESPNN = 0`, disabling `ansi`/`simd`).
- **Windows Serial / USB CDC:** Windows COM ports (`COMx`) can drop frames or reset if another serial monitor (e.g., Arduino Serial Monitor) is open, or if a charge-only USB cable is used. Always close Arduino Serial Monitor before running `play_scene.py` or `board_check.py`.
- **Windows PowerShell env vars:** `A1_URL=... uvicorn ...` syntax in `README.md` is bash-only; PowerShell requires `$env:A1_URL="http://127.0.0.1:8001"` on a separate statement.
- **Line endings / file encoding:** `export_model.py` and `play_scene.py` open files without explicit `encoding="utf-8"` in places, though payloads are ASCII.
