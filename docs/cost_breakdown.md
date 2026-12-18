# Cost Breakdown, Energy Estimate & Battery Reasoning (`TEAM = 21`)

All board timing and byte numbers are from [run_21_d1_final_sramsimd.json](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/run_21_d1_final_sramsimd.json) (`sram + simd`, final settings, 300 s Day 1). Hub timings are from [run_21_d1_hub.json](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/run_21_d1_hub.json) and [run_21_day2_d2_final.json](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/run_21_day2_d2_final.json). Sketch build size: **`412,363` B flash (`31%`)**, **`43,292` B RAM (`13%`)** (Arduino IDE build output).

---

## 1. Section 6 Cost Breakdown Table

| Stage | Where | Memory (bytes, where) | Time per run | Runs per second | Share of processor |
|---|---|---|---:|---:|---:|
| **MFCC features (A2)** | board | `56,920 B` SRAM *(computed from `features.h` + `fbuf` + `wordWin`)* | `1,777 us` (`1.78 ms`) | `50` (`14,999 / 300 s`) | `8.89%` (`26,664.9 ms`) |
| **Word model (A3, `ptq8`)** | board | `43,416 B` weights+biases in SRAM *(+ `10,240 B` shared `mlpRun` buffers)* | `695 us` (`688.2 us` warm bench) | `10` (`50 / 5`, `2,991` runs) | `0.69%` (`2,080.1 ms`) |
| **Gesture model (A4, `qat8`)** | board | `41,048 B` weights+biases in SRAM *(+ `2,400 B` `gestWin`)* | `640 us` (`623.0 us` warm bench) | `3.33` (`50 / 15`, `994` runs) | `0.21%` (`636.9 ms`) |
| **Detection + door rules** | board | `~364 B` SRAM *(computed from `door_logic.h`)* | `2.51 us` *(derived: `10,016 us / 3,985` checks)* | `13.33` (`word + gest`) | `0.00%` (`10.0 ms`) |
| **Sending results** | board | — *(writes directly to USB Serial)* | `44.1 us` *(derived: `3,570 us / 81` frames)* | `44` `'V'` + `37` `'C'` per day | `0.00%` (`3.6 ms`) |
| **Framing, CRC, buffers** | board | `3,165 B` SRAM *(computed from `doorbell_system.ino`)* | — | continuous | `3.23%` (`9,676.2 ms`) |
| **Total busy** | board | — | **`39,071.7 ms` / 300 s** | — | **`13.02%`** |
| **Link: board to hub** | USB | `10,170,013 B` in, `1,928 B` out per day | — | — | — |
| **Battery model (A1)** | laptop | `385` params (`1,540 B` f32) | `13.71 ms` (D1) / `15.72 ms` (D2) avg | per decision (`37` D1 / `35` D2) | — |
| **Reply (`hub/reply.py`)** | laptop | template (no LM loaded) | `0.02 ms` (D1) / `0.00 ms` (D2) avg | per decision | — |

- **Compute share contrast:** MFCC feature extraction takes **`8.89%`** of the processor, nearly **10x more** than both neural networks combined (**`0.90%`**, `0.69% + 0.21%`).
- **Bytes & Privacy:** On Day 1, **`10,170,013 B` (~10.17 MB)** entered the board (`9,795,000 B` audio + `375,000 B` motion + framing) and only **`1,928 B` (~1.9 KB)** left it (`44` detections + `37` actions + summary). If raw 16 kHz 16-bit PCM audio were streamed out instead, **`9,600,000 B` (9.60 MB)** of raw sound would leave the house per 5-minute compressed day (~`4,979x` more data than `1,928 B`).
- **Hub end-to-end decision-to-reply latency:** `1021.9 ms` avg (`2106.4 ms` max) on Day 1 (`run_21_d1_hub.json`), and `1202.5 ms` avg (`2113.4 ms` max) on Day 2 (`run_21_day2_d2_final.json`).

---

## 2. Energy Estimate (Datasheet Values, 240 MHz, Radios Off)

From the **Espressif ESP32-S3 Series Datasheet**, *Section 5 Electrical Characteristics — Table "Current Consumption in Modem-sleep Mode"* (CPU `240 MHz`, Wi-Fi/BLE radios off, RTC peripherals enabled, `3.3 V` supply — **datasheet values, not bench-measured**):
- $I_{\text{idle}} = 28\text{ mA} \implies P_{\text{idle}} = 3.3\text{ V} \times 0.028\text{ A} = 0.0924\text{ W}$
- $I_{\text{active}} = 32\text{ mA} \implies P_{\text{active}} = 3.3\text{ V} \times 0.032\text{ A} = 0.1056\text{ W}$
- Extra active power above idle: $P_{\text{active}} - P_{\text{idle}} = 0.0132\text{ W}$

Because USB streaming keeps the chip out of sleep, day energy is:
$$E_{\text{day}} = P_{\text{idle}} \times 300\text{ s} + t_{\text{busy}} \times (P_{\text{active}} - P_{\text{idle}})$$
Idle baseline for 300 s: $0.0924\text{ W} \times 300\text{ s} = \mathbf{27.720\text{ J}}$.

| Configuration | `busy_total` (s) | Extra AI+USB Energy (J) | Neural Models Only (J) | Total Day Energy (J) |
|---|---:|---:|---:|---:|
| **`flash + c`** (`run_21_d1_final_c.json`) | `53.3194 s` (`17.77%`) | `0.7038 J` | `0.2240 J` (`12.913 + 4.056 s`) | **`28.424 J`** |
| **`sram + simd`** (`run_21_d1_final_sramsimd.json`) | `39.0717 s` (`13.02%`) | `0.5157 J` | `0.0359 J` (`2.080 + 0.637 s`) | **`28.236 J`** |
| **Saving (`flash+c` -> `sram+simd`)** | **`-14.248 s`** | **`-0.188 J` (`-26.7%`)** | **`-0.188 J` (`-84.0%`)** | **`-0.188 J` (`-0.66%` of total)** |

**Idle power dominates:** `27.720 J` (`98.2%` of the `28.236 J` total day energy) is the 240 MHz idle baseline while waiting for USB bytes. Thus `sram + simd` cuts neural-network model energy by **`84.0%`** (`0.224 J -> 0.036 J`), which is **`0.188 J`** or **`0.66%`** of total day energy.

---

## 3. Battery Reasoning (Assignment 1 Model vs. Real Hardware)

- **Measured A1 model behaviour** (`battery_v=3.7, temp_c=28.0, wifi_rssi_dbm=-60, age_months=8`):
  - `rings_per_day = 0` -> **`133.19` days**
  - `rings_per_day = 5` -> **`88.75` days**
  - `rings_per_day = 12` -> **`65.18` days**
  - `rings_per_day = 30` -> **`36.09` days**
- **What A1 sees vs. what changes in a real battery:**
  - The A1 model **only** receives `[battery_v, temp_c, rings_per_day, wifi_rssi_dbm, age_months]`; it **cannot see** board compute time (`13.02%` vs `17.77%` busy, MFCC cost, or `flash+c` vs `sram+simd`).
  - In a real battery-powered doorbell, **every visitor** triggers Wi-Fi wake-up and notification transmission (hundreds of mA), which dominates energy far more than `0.036 J` of `sram+simd` inference—matching why A1 drops from `133.19` days (`0` rings) to `36.09` days (`30` rings). Meanwhile, cutting continuous MCU busy time (`17.77% -> 13.02%`) reduces active CPU draw and allows deeper sleep between frames in a real deployment, though our A1 model does not observe that saving.
