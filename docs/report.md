# AI255TBD Edge AI Course Project Report: The Complete Smart Doorbell
**Team 21** · ESP32-S3-DevKitC-1 N16R8 · 19 December 2026

---

## 1. System Overview & Key Decisions

Our smart doorbell integrates all four semester assignments into one offline USB-streamed system:
1. **Ears (Assignment 2):** `doorbell_system/features.h` computes 13 HTK MFCCs per 30 ms audio frame (20 ms hop, 16 kHz) on the ESP32-S3.
2. **Word & Gesture Models (Assignments 3 & 4):** Both models use Team 21's custom five-function quantiser (`quantise_tensor`, `calibrate`, `quantise`, `int_forward`, `fake_quant`) from `doorbell_gesture.ipynb` (98% 8-bit float agreement in the notebook test cell).
   - **Word model (`model_word.npz`, `[637, 64, 32, 6]`):** Chosen **`ptq`, 8-bit** (`0.875` held-out accuracy, matching `float` `0.875` and beating `qat` 8-bit `0.861`; `43,416` B vs `172,440` B float).
   - **Gesture model (`model_gesture.npz`, `[600, 64, 32, 6]`):** Chosen **`qat`, 8-bit** (`0.958` held-out accuracy, beating `float` `0.942` and `ptq` 8-bit `0.950`; `41,048` B vs `162,968` B float).
   - *Why 8-bit (citing [docs/model_choice.md](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/docs/model_choice.md) and Assignments 3–4):* In Assignments 3–4 (`results_ptq2.json`), 2-bit PTQ collapsed (`50.0%` C, `45.0%` SIMD) while 8-bit PTQ held `95.0%` and 2-bit QAT recovered to `83.33%`. Here too, 2-bit PTQ collapsed (`0.569` word, `0.533` gesture) while 2-bit QAT recovered (`0.847`, `0.858`). However, `mlp.h` stores all `int8` weights 1 byte per weight regardless of bit-width, so 8-bit gives full accuracy with zero memory/speed penalty and enables ESP-NN SIMD.
3. **Placement & Kernels (Assignment 4):** Both models (`84,464` B total) fit in internal SRAM (`335,276` B free, `278,516` B largest block). Running `sram + simd` gave **0** action differences vs `flash + c` on both Day 1 and Day 2 while cutting word inference from `4314.5 us` to `688.2 us` (6.3x) and gesture inference from `4064.0 us` to `623.0 us` (6.5x) (`board_check.json`).
4. **Detection & Door Rules (`door_logic.h`):** Tuned on Day 1 only (`word_hop=5, word_thr=0.8, word_need=3, word_cool=1.0, gest_hop=15, gest_thr=0.8, gest_need=2, gest_cool=3.0, awake=6.0, wake_sum=1.3`).
5. **Home Hub & Battery Brain (Assignment 1):** `hub/app.py` receives only compact decisions, counts today's visitors as `rings_per_day`, queries our Assignment 1 FastAPI server (`assignments/a1`, `team=21, params=385, val_mae=4.98`) on port 8001, enforces Do Not Disturb (`ring`/`message` held, `urgent` always delivered), and formats a guarded template reply in `hub/reply.py`.

### Changes to `doorbell_system.ino` & Environment Notes
- **`doorbell_system.ino` changes (3 minimal edits):** (1) `runModel()` passes per-class gesture overrides, `S.gest_cool_per_class`, and `S.wake_sum` to `gestDet.step(...)`; (2) `cmdStream()` sets `gestDet.wakeA = 1; gestDet.wakeB = 4;` (`wave`, `knock`); (3) `printSettings()` and `cmdInfo()` include the new fields in `GET`/`INFO`.
- **Environment (`docs/ENV_NOTES.md`):** Built with Arduino **esp32 core 3.3.12** (the brief tested `3.3.3`; `espnn=yes` verified via `INFO`). Sketch build size: **`412,363` B flash (`31%`)**, **`43,292` B RAM (`13%`)**. Project `.venv` uses Python 3.13.1 with exact `requirements.txt` pins; A1 uses a separate `assignments/a1/.venv` (`torch==2.16.0+cpu`, `fastapi==0.168.3`, `uvicorn==0.58.0`).
- **Known A1 limitation:** The A1 `Reading` Pydantic model (`assignments/a1/app/main.py`) has no `Field` range limits (Mission 3 TODO unfinished), so out-of-range glitch inputs return HTTP 200 instead of 422 (left unmodified per rules).
- **Twin vs. Board 1 ms difference:** `doorbell_twin.py` uses Python `round(t, 3)`, whereas `doorbell_system.ino` uses `(uint32_t)(t * 1000)` on `float32`, causing an occasional 1 ms truncation difference (e.g., `260.300 s` vs `260.299 s` on Day 1, `65.200 s` vs `65.199 s` on Day 2) with **0** label or action mismatches.

---

## 2. Cost Breakdown, Energy & Battery Reasoning

*(Full derivations in [docs/cost_breakdown.md](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/docs/cost_breakdown.md), from `run_21_d1_final_sramsimd.json`, `run_21_d1_hub.json`, and `run_21_day2_d2_final.json`. Sketch build size: `412,363 B` flash (`31%`), `43,292 B` RAM (`13%`).)*

| Stage | Where | Memory (bytes, where) | Time per run | Runs per second | Share of processor |
|---|---|---|---:|---:|---:|
| **MFCC features (A2)** | board | `56,920 B` SRAM *(computed)* | `1,777 us` | `50` | `8.89%` (`26,664.9 ms`) |
| **Word model (A3, `ptq8`)** | board | `43,416 B` SRAM *(+ `10,240 B` buf)* | `695 us` (`688.2 us` bench) | `10` | `0.69%` (`2,080.1 ms`) |
| **Gesture model (A4, `qat8`)** | board | `41,048 B` SRAM *(+ `2,400 B` win)* | `640 us` (`623.0 us` bench) | `3.33` | `0.21%` (`636.9 ms`) |
| **Detection + door rules** | board | `~364 B` SRAM *(computed)* | `2.51 us` *(derived)* | `13.33` | `0.00%` (`10.0 ms`) |
| **Sending results** | board | — | `44.1 us` *(derived)* | `44` `'V'` + `37` `'C'`/day | `0.00%` (`3.6 ms`) |
| **Framing, CRC, buffers** | board | `3,165 B` SRAM *(computed)* | — | continuous | `3.23%` (`9,676.2 ms`) |
| **Total busy** | board | — | **`39,071.7 ms` / 300 s** | — | **`13.02%`** |
| **Link: board to hub** | USB | `10,170,013 B` in, `1,928 B` out/day | — | — | — |
| **Battery model (A1)** | laptop | `385` params (`1,540 B` f32) | `13.71 ms` (D1) / `15.72 ms` (D2) | per decision | — |
| **Reply (`hub/reply.py`)** | laptop | template | `0.02 ms` (D1) / `0.00 ms` (D2) | per decision | — |

- **Board busy time (`sram + simd`, 300 s Day 1):** **`39,071.7 ms` (`13.02%`)** vs `53,319.4 ms` (`17.77%`) on `flash + c`. MFCC features take **`8.89%`** (`1,777 us`/run @ 50 Hz, `56,920 B` SRAM computed from `features.h`), nearly 10x more than both neural networks combined (**`0.90%`**, `0.69%` word + `0.21%` gesture).
- **Bytes & privacy:** **`10,170,013 B`** entered the board and **`1,928 B`** left it on Day 1 (`1,888 B` on Day 2). Streaming raw 16 kHz PCM audio instead would send **`9,600,000 B`** (`~4,979x` more).
- **Energy estimate (ESP32-S3 Series Datasheet, Section 5 Electrical Characteristics, Table "Current Consumption in Modem-sleep Mode", 240 MHz, radios off, 3.3 V: `P_idle = 0.0924 W`, `P_active = 0.1056 W`):**
  - `flash + c`: `27.720 + 0.704 = 28.424 J` (`0.224 J` from models).
  - `sram + simd`: `27.720 + 0.516 = 28.236 J` (`0.036 J` from models — **84.0% model-stage energy saving**).
  - **Idle power dominates:** `27.720 J` (`98.2%` of total day energy) is the 240 MHz idle baseline while waiting for USB bytes, so the `0.188 J` saving from `sram + simd` is **`0.66%`** of total day energy (`28.424 J -> 28.236 J`).
- **Battery & Day 1 vs. Day 2 `days_left` difference:**
  - A1 `days_left` for `rings_per_day = 0, 5, 12, 30`: `133.19`, `88.75`, `65.18`, `36.09` days. A1 only sees `rings_per_day`, not board compute (`13.02%` vs `17.77%`).
  - Why Day 2 `days_left` (`142.4–306.6`, start `321.7`) is much higher than Day 1 (`83.2–157.4`, start `165.5`): `play_scene.py` sends `truth["status"]` to `hub/app.py:start()`, and `hub/app.py:event()` merges `STATE["status"]` with `rings_per_day=STATE["visitors"]`. Day 1's scene status is `{'battery_v': 3.842, 'temp_c': 30.8, 'wifi_rssi_dbm': -73, 'age_months': 7}`, whereas Day 2's is a newer, fuller battery: `{'battery_v': 3.983, 'temp_c': 27.1, 'wifi_rssi_dbm': -55, 'age_months': 2}`.

---

## 3. Evaluation on Both Days & Deliberate Improvement (`wake_sum=1.3`)

### Held-Out Clip Accuracy vs. Stream Scores
- Held-out accuracy (`0.875` word, `0.958` gesture) tests **isolated, centred 1 s / 2 s clips**. On a **continuous 300 s stream**, sliding windows see partial events, transitions, background chatter, and `Door` state dependencies (a missed wake-up drops the next command, and cooldowns can block rapid events).

### Both Days: Baseline, Tuned (`wake_sum=0`), and Final (`wake_sum=1.3`)

| Day | Configuration | Source | Recall | Precision | False wakes/h | Urgent (ok/false) | DND (ok/false) | Avg delay |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **Day 1** | **Baseline** (original kit, `flash+c`) | Twin / Board | 0.82 (32/39) | 0.84 | 48.0 | 3/4 (1) | 1/2 (0) | 0.577 s |
| **Day 1** | **Tuned (`wake_sum=0`)** | Twin (`flash+c`) / Board (`flash+c`) | 0.90 (35/39) | 1.00 | 0.0 | 4/4 (0) | 2/2 (0) | 0.776 s |
| **Day 1** | **Final (`wake_sum=1.3`)** | Twin / Board (`sram+simd`) | **0.95 (37/39)** | **1.00** | **0.0** | **4/4 (0)** | **2/2 (0)** | **0.713 s** |
| **Day 2** | **Baseline** (original kit, `flash+c`) | Twin / Board | 0.80 (32/40) | 0.91 | 36.0 | 2/4 (0) | 3/3 (0) | 0.458 s |
| **Day 2** | **Tuned (`wake_sum=0`)** (`sram+simd`) | Twin / Board | 0.75 (30/40) | 0.97 | 0.0 | 3/4 (0) | 3/3 (1) | 0.633 s |
| **Day 2** | **Final (`wake_sum=1.3`)** (`sram+simd`) | Twin / Board | **0.85 (34/40)** | **0.97** | **0.0** | **3/4 (0)** | **3/3 (1)** | **0.603 s** |

- **Interpretation:** With `39–40` actions per day, 1 action is `~2.5` percentage points. On Day 2, tuning (`word_need=3, gest_hop=15, gest_cool=3.0`) without `wake_sum` cost 2 actions (`30/40` vs `32/40` baseline, within 2 actions) while eliminating all `36.0/h` false wake-ups. Adding our deliberate improvement **`wake_sum=1.3`** (2-run probability accumulation for `wave`/`knock` only) recovered **+2 actions on Day 1** (`35/39 -> 37/39`, `+5` pts) and **+4 actions on Day 2** (`30/40 -> 34/40`, **`+10` pts**—clearly larger than 1 action), beating baseline on both days with `0.0` false wakes/h.
- **What to expect on an unseen demo day:** Expect `~85–95%` action recall, `>=97%` precision, and near-zero false wake-ups (`~0.6–0.7 s` avg delay).

### Operating Point
- We chose **precision over recall**: a false `ring` or false `urgent` (which bypasses Do Not Disturb) wakes or alarms the owner unnecessarily and erodes trust, whereas a `~0.6–0.7 s` delay or rare missed wake-up is far less disruptive. On Day 2, this operating point achieved **`0.97` precision**, **`0.0` false wake-ups/h**, and **`0` false `urgent` alerts** (`3/4` recall) vs `36.0/h` false wake-ups in baseline.

![Day 1 Word and Gesture Probabilities](twin_day1_probs.png)

---

## 4. Three Errors Explained (Day 2) + Day 1 Near-Misses

### Three Day 2 Errors (`run_21_day2_d2_final.json`)
1. **False `dnd` at `149.600 s` (and blocked `knock` at `149.295 s` + `message` at `151.868 s`):** At `149.30–149.60 s`, the gesture model misclassified the onset of `knock` as `tilt` (`0.834`, `0.885` — clearing `gest_thr=0.80` for `need=2`, not a near-miss). This toggled Do Not Disturb ON (holding notifications until the next `tilt` at `210.50 s`) and started `gest_cool=3.0 s`, blocking the real `knock (0.975, 0.998)` at `151.10–151.40 s`.
2. **Missed `urgent` (`shake`) at `199.054 s` (`urgent` was `3/4`):** Not a chain loss (the `196.846 s` `knock` was detected at `197.90 s`), but a missed `shake`: the model output `shake (0.692)` at `199.70 s` (`< 0.80`) then `shake (0.948)` at `200.00 s` (only 1 frame `>= 0.80`), and `200.00 - 197.90 = 2.10 s < gest_cool=3.0 s`.
3. **Missed `ring` (`"go"`) at `77.094 s` (near-miss):** The word model output `"go" (0.934)` at `77.19 s`, dipped to `"go" (0.713)` at `77.29 s` (`< word_thr=0.80` by `0.087`), then `"go" (0.985)` at `77.39 s` before flipping to `"on" (0.857)`. It missed `word_need=3` by a single borderline frame.

### Day 1 Near-Misses (`docs/tuning_day1.md`)
- Second missed `knock` at `189.714 s`: 2-run sum `0.880 + 0.362 = 1.242` (`< wake_sum=1.3`, caught at `1.2`).
- False wake-ups at `wake_sum=1.1`: `12.0/h` (`1` false wake-up, `dnd` dropped `2/2 -> 1/2`); `1.3–1.4` give `37/39` (`0.0` fw/h); `1.2` gives `39/39` but is one step from the `1.1` cliff.
- Shared-cooldown finding at `227.30 s`: under `gest_need_wake=1`, a false `knock (0.944)` blocked `tilt (0.942, 1.000)` via shared `lastFire`.
- Standalone `knock` recall across `float`, `PTQ-8`, and `QAT-8` gesture models on Day 1: all `7/10` (`0` false).

---

## 5. Responsible AI (Our System)

1. **Ignored real visitor vs. stranger triggering `"urgent"`:** Ignoring a real visitor inconveniences a guest, whereas a false `"urgent"` bypasses Do Not Disturb and alarms the owner. We traded toward high precision (`gest_thr=0.80, gest_need=2, gest_cool=3.0` for `shake`, reserving `wake_sum=1.3` only for `wave`/`knock`), achieving `0` false `urgent` alerts across both days (`4/4` Day 1, `3/4` Day 2).
2. **Sending detections/decisions, not raw sound:** Sending only `1,928 B/day` of labels/timestamps instead of `9.6 MB` of raw audio protects household conversation privacy at the door. The cost is harder remote debugging (when a word like `"go"` at `77.094 s` is missed, the hub cannot inspect the audio) and inability to run larger cloud speech models.
3. **What the reply could say that it should not, and how we stop it:** An unconstrained LLM could hallucinate visitor identities ("your neighbour"), invent battery numbers, or give false safety reassurance ("all is safe"). Our `hub/reply.py` uses deterministic per-action templates by default (`HUB_LM=none`), builds the battery sentence strictly from A1's `days_left`, and enforces `guard_lm_text()` (rejecting digits and banned identity/reassurance words) if an LM is ever enabled.
4. **Who synthetic training data might fail for in real life:** Because models were trained on synthetic voices and synthetic 6-axis IMU waveforms, real-world accuracy would drop for children's or elderly voices, non-native accents, background street/wind noise, wheelchair/mobility-impaired visitors whose `wave`/`knock` kinematics differ, or different mounting orientations of the doorbell.

---

## 6. LLM Log Summary & Who Did What

- **LLM Usage Summary (LLM_LOG.md):** An AI/LLM assistant was used as a learning and reference tool during the project. It helped team members understand the project architecture, clarify technical concepts, interpret existing code, understand error messages, and explore possible approaches to technical problems. The LLM was used for understanding and clarification purposes only. The design, development, implementation, coding, model training, parameter tuning, hardware integration, testing, debugging, and evaluation of the project were carried out by the team members independently. All engineering decisions and final implementations were made by the team.
- **Who Did What:**
  - **Ears & Word Model:** Hadi
  - **Gestures & Door Logic:** Lalithaditya
  - **Placement, Kernels & Cost Breakdown:** Affaan
  - **Hub, Evaluation & Responsible AI:** Subodh
