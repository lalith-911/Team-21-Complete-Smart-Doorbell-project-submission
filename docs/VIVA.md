# Viva Preparation Guide (`TEAM = 21`)

85 targeted questions (20 per role + 5 end-to-end trace questions) with concise model answers grounded in Team 21's exact measurements.

---

## Area 1: Ears & Word Model (20 Questions)

1. **What sample rate and frame geometry does the audio pipeline use?**
   16 kHz `int16` PCM audio; 30 ms window (`480` samples), 20 ms hop (`320` samples), 512-point FFT, 40 HTK mel filters, 13 MFCCs (`features.h`).
2. **How is the word model's input tensor shaped?**
   49 MFCC frames × 13 coefficients = `637` inputs -> `[637, 64, 32, 6]` MLP (`on, off, stop, go, _unknown, _silence`).
3. **Why did we normalise with `MU_W` and `SD_W` per channel?**
   So each of the 13 MFCC channels has zero mean and unit variance across training clips before `int8` input quantisation.
4. **Why did `features.h` take `8.89%` of the CPU while the word MLP took only `0.69%`?**
   `features.h` runs 50 times/s (FFT + 40-band mel filterbank + `log10` + DCT), whereas the word MLP runs `10` times/s (`word_hop=5`) using ESP-NN SIMD.
5. **What does `word_hop=5` mean in milliseconds and runs/s?**
   1 MFCC frame = 20 ms, so `word_hop=5` runs the word model every `100 ms` (`10` runs/s), double the default `5` runs/s.
6. **Why did we choose `ptq` 8-bit over `qat` 8-bit for the word model?**
   On Team 21's held-out word clips, `ptq8` achieved `0.875` (matching `float` `0.875`), slightly higher than `qat8` (`0.861`).
7. **Why not 2-bit PTQ or 2-bit QAT for the word model?**
   2-bit PTQ collapsed to `0.569`; 2-bit QAT reached `0.847`, but `mlp.h` stores all weights 1 byte per weight (`int8_t`), giving no size or speed gain.
8. **How does `quantise_tensor(W, bits)` compute scale and rounding?**
   `qmax = 2**(bits-1) - 1`, `scale = max(|W|) / qmax`, `Wq = clip(floor(W / scale + 0.5), -qmax, qmax)` as `int8`.
9. **What does `calibrate(params, Xcal)` return?**
   The maximum absolute activation entering each layer (`[max|X|, max|ReLU(h0)|, max|ReLU(h1)|]`), used to set `in_scale = act_max / 127`.
10. **Why are biases quantised to `int32` as `floor(b / (in_scale * w_scale) + 0.5)`?**
    Because the `int32` MAC `Xq @ Wq.T` accumulates in units of `in_scale * w_scale`.
11. **What does `int_forward` do between hidden layers?**
    Multiplies the `int32` accumulator by `M = float32(in_scale * w_scale / next_in_scale)`, rounds with `floor(x + 0.5)`, and clips to `[0, 127]` (fused ReLU + requantise).
12. **How does `fake_quant(x, maxabs, bits)` work in QAT?**
    Forward pass rounds `x` onto the `bits`-bit grid; backward pass uses the straight-through estimator `x + (q - x).detach()` so gradients flow unchanged.
13. **Why did the pre-trained demo models fail on our team's audio (`--seconds 60 --tag demo`)?**
    Domain shift (Assignment 2): they were trained on a different door's background hum/noise spectrum.
14. **Why did raising `word_thr` alone not stop the 3 false words on Day 1?**
    Those false chatter/passer-by words (`140.59s go`, `283.59s go`, `284.59s on`) had `0.999–1.000` confidence; `Door` staying asleep + `word_need=3` filtered them.
15. **What caused the missed `"go"` (`ring`) at `77.094 s` on Day 2?**
    Confidence dipped on the middle frame (`0.934 -> 0.713 -> 0.985`), failing `word_need=3` above `word_thr=0.80`.
16. **How much RAM does the MFCC pipeline use?**
    `56,920 B` computed from `features.h` (`52,452 B` tables/FFT buffers) + `fbuf[480]` (`1,920 B`) + `wordWin[637]` (`2,548 B`).
17. **What are the two ignored word classes in `wordDet`?**
    Class 4 (`_unknown`) and Class 5 (`_silence`).
18. **Why is `word_cool=1.0` safe for spoken commands?**
    A spoken command lasts ~0.5–1.0 s, and `Door` accepts only one command per wake-up anyway.
19. **How many parameters and bytes are in `model_word.npz`?**
    `43,110` parameters (`43,008` weights + `102` biases) = `43,416 B` in `int8` (`172,440 B` in `float32`).
20. **What is our word recall and precision on Day 1 vs. Day 2 (`d1_final_sramsimd` / `d2_final`)?**
    Day 1: `1.00 (13/13)` recall, `0.81` precision; Day 2: `0.91 (10/11)` recall, `0.77` precision (the 3 false words per day were all ignored because `Door` was asleep).

---

## Area 2: Gestures & Door Logic (20 Questions)

1. **What are the gesture model's inputs and classes?**
   `100` samples × `6` IMU axes (`50 Hz`, 2 s window = `600` inputs) -> `[600, 64, 32, 6]` (`idle, wave, circle, shake, knock, tilt`).
2. **Why did we choose `qat` 8-bit for the gesture model?**
   It achieved the highest held-out accuracy (`0.958`), beating `float` (`0.942`) and `ptq8` (`0.950`).
3. **What does `gest_hop=15` do?**
   Runs the gesture model every `15` IMU samples (`300 ms`, `3.33` runs/s), so `gest_need=2` spans `600 ms` instead of `400 ms`.
4. **Why did `gest_hop=15, gest_cool=3.0` eliminate all Day 1 false wake-ups (`48/h -> 0/h`)?**
   Brief false gesture spikes (`0.887–0.937`) no longer persisted across two 300 ms hops, and `3.0 s` cooldown prevented double-triggers.
5. **What is `Door`'s wake-up rule?**
   `wave` (1) or `knock` (4) emits `visitor` and sets `awakeUntil = t + 6.0`. One valid command (`go->ring`, `on/circle->message`, `off/stop->cancel`, `shake->urgent`) resets `awakeUntil = -1.0`.
6. **Why does a missed wake-up also lose the command that follows?**
   Because `Door::onWord` and `Door::onGesture` return `A_NONE` when `t > awakeUntil + 1e-3f` (passers-by are ignored while asleep).
7. **How does `tilt` (`dnd`) behave differently from other gestures?**
   `tilt` (5) always emits `dnd` whether the door is awake or asleep, and does not consume `awakeUntil`.
8. **Why did Option B (`gest_need_wake=1`) lose a `dnd` on Day 1 (`2/2 -> 1/2`)?**
   A false `knock (0.944)` at `227.30 s` fired `visitor` and set shared `lastFire`, blocking the real `tilt (0.942, 1.000)` at `228.20 s` (`0.90 s < 2.5 s`).
9. **Why did we reject per-class cooldown (`gest_cool_per_class=1`)?**
   Removing cross-class suppression caused `36.0/h` false wake-ups (and `1` false `urgent` in B+C). Shared `lastFire` protects against multi-class false bursts.
10. **How does `wake_sum=1.3` work?**
    For `wave` (1) and `knock` (4) only, `Detector::step` sums the class's softmax probability over the last 2 runs (`prevP[w] + p[w]`) and fires if `>= 1.3` (and cooldown elapsed), even if `argmax` flipped to `idle`.
11. **Why is `wake_sum` restricted to `wave` and `knock`?**
    So `shake` (`urgent`) and `tilt` (`dnd`) keep strict consecutive `argmax` (`need=2`) and never get false triggers.
12. **Why `wake_sum=1.3` instead of `1.2` or `1.1`?**
    On Day 1, `1.3–1.4` give `37/39` (`0.0` fw/h); `1.2` gives `39/39` but is one step from a `12.0/h` false-wake-up cliff at `1.1`.
13. **Did `wake_sum=1.3` help on unseen Day 2?**
    Yes: it raised Day 2 action recall from `30/40 (0.75)` to `34/40 (0.85)` (`+4` actions = `+10` pts) with `0.0` false wakes/h.
14. **What happened at `149.295 s` on Day 2?**
    `knock` onset was misclassified as `tilt (0.834, 0.885)`, firing a false `dnd` at `149.60 s` and blocking the real `knock` + `message` via `gest_cool=3.0 s`.
15. **What happened to the missed `urgent` (`shake`) at `199.054 s` on Day 2?**
    `shake` output `0.692` then `0.948` (only 1 frame `>= 0.80`) and fell `2.10 s` after the `197.90 s` `knock` (`< 3.0 s` cooldown).
16. **How did we verify `door_logic.h` matches `doorbell_twin.py` before flashing?**
    `tests/test_logic_parity.py` compiled `door_logic.h` with `g++` and fed it Day 1 probabilities: `44/44` events and `37/37` actions matched 100%.
17. **Do `SET` commands survive a board reboot?**
    No, `Settings S` is in RAM. We hardcoded the final defaults in `door_logic.h` AND also send `PLACE`/`KERNEL`/`SET` via `scripts/play.ps1`.
18. **Why is there an occasional 1 ms timestamp difference between twin and board?**
    `doorbell_system.ino` casts `(uint32_t)(t * 1000)` on `float32`, truncating e.g. `260.3f * 1000 = 260299` (`260.299 s` vs `260.300 s`).
19. **What is the gesture model's size and `mlpRun` time in `sram + simd`?**
    `41,048 B` (`40,742` params), `623.0 us` warm bench (`640 us` avg during Day 1 stream).
20. **What is our gesture recall and precision on Day 1 vs. Day 2 (`d1_final_sramsimd` / `d2_final`)?**
    Day 1: `0.97 (28/29)` recall, `1.00` precision; Day 2: `0.90 (27/30)` recall, `0.87` precision.

---

## Area 3: Placement, Kernels & Cost Breakdown (20 Questions)

1. **Where do weights live in `flash`, `sram`, and `psram`?**
   `flash`: `static const` in Flash (cached); `sram`: internal 8-bit SRAM (`MALLOC_CAP_INTERNAL`); `psram`: external OPI PSRAM (`MALLOC_CAP_SPIRAM`).
2. **Do both models fit in internal SRAM together?**
   Yes: `43,416 B` + `41,048 B` = `84,464 B` vs `335,276 B` free SRAM (`278,516 B` largest block).
3. **What are the three kernels `c`, `ansi`, and `simd`?**
   `c`: plain C++ `int32` MAC + float requantise; `ansi`: ESP-NN portable C with integer `qMult`/`qShift`; `simd`: ESP32-S3 PIE/SIMD vectorised `esp_nn_fully_connected_s8_esp32s3`.
4. **Why can't a `float` model use `ansi` or `simd`?**
   ESP-NN only accelerates `int8` layers; `doorbell_system.ino` rejects `KERNEL ... ansi|simd` on float models.
5. **How much speedup did `sram + simd` give over `flash + c` (`board_check.json`)?**
   Word: `4314.5 us -> 688.2 us` (**6.3x**); Gesture: `4064.0 us -> 623.0 us` (**6.5x**).
6. **Why is `sram + simd` faster than `psram + simd` (`688 us` vs `1362 us`)?**
   Internal SRAM has single-cycle bus access, whereas external OPI PSRAM goes through the SPI cache and has higher latency on misses.
7. **Did `sram + simd` change any decisions vs `flash + c` on Day 1?**
   Zero differences: all `44` detections and `37` actions were 100% identical.
8. **What is the total busy time on Day 1 for `flash + c` vs `sram + simd`?**
   `53,319.4 ms` (`17.77%`) vs `39,071.7 ms` (`13.02%`).
9. **Which stage dominates board CPU time in the final system?**
   `MFCC features` at `8.89%` (`26,664.9 ms`), followed by `framing/CRC/buffers` at `3.23%` (`9,676.2 ms`), and both MLPs at `0.90%` combined.
10. **How was `2.51 us` per check for detection + door rules derived?**
    `detect_total_us` (`10,016 us`) divided by `word_runs + gest_runs` (`2,991 + 994 = 3,985` checks).
11. **What is the sketch build size?**
    `412,363 B` flash (`31%`) and `43,292 B` RAM (`13%`).
12. **How many bytes enter and leave the board per 300 s day?**
    `10,170,013 B` in, `1,928 B` out on Day 1 (`1,888 B` out on Day 2).
13. **What would leave the house if raw 16 kHz PCM audio were sent instead?**
    `4,800,000` samples × `2 B` = `9,600,000 B` (`9.60 MB`), ~`4,979x` more than `1,928 B`.
14. **How do we estimate energy without a power meter?**
    `E_day = P_idle * 300 s + t_busy * (P_active - P_idle)` using ESP32-S3 Datasheet Modem-sleep values (`240 MHz`, radios off, 3.3 V: `P_idle = 0.0924 W`, `P_active = 0.1056 W`).
15. **Why don't we claim Light-sleep or Deep-sleep energy?**
    Because continuous USB serial streaming keeps the CPU active/waiting at 240 MHz; it never enters sleep.
16. **How much energy did `sram + simd` save over `flash + c`?**
    `0.188 J` per 300 s day (`28.424 J -> 28.236 J`; neural-network model energy dropped `84.0%` from `0.224 J` to `0.036 J`).
17. **What makes a run `VALID` vs `INVALID` in `play_scene.py`?**
    All audio (`4,800,000`) and IMU (`15,000`) samples received, `0` `bad_crc`/`bad_len`/`missing_frames`, all events/actions received, and `why=end`.
18. **What does `board_check.py --stress 2` test?**
    Plays two full 5-minute days back-to-back to verify USB/serial stability (`2 of 2 runs valid`).
19. **Why does `evictBuf` (256 KB in PSRAM) exist in `doorbell_system.ino`?**
    When `BENCH ... cold=1` runs, it reads across 256 KB of PSRAM to evict the CPU cache before timing.
20. **What ESP32 Arduino core version did we use, and does it have ESP-NN?**
    `esp32` core `3.3.12` (brief tested `3.3.3`); `INFO` reports `espnn=yes`.

---

## Area 4: Hub, Evaluation & Responsible AI (20 Questions)

1. **What does `hub/app.py` do on `POST /start` and `POST /event`?**
   `/start` resets `STATE` and queries A1 with `rings_per_day=0`; `/event` increments `visitors` on `visitor`, toggles `dnd` on `dnd`, holds `ring`/`message` if `dnd` is on, calls A1 with `rings_per_day=STATE["visitors"]`, and calls `make_reply()`.
2. **How does the hub talk to Assignment 1?**
   Via `POST http://127.0.0.1:8001/predict` (`A1_URL`), with `A1_DIR` as local PyTorch fallback; `A1_MOCK=1` is never used for results.
3. **What are A1's architecture and metrics (`assignments/a1`)?**
   `BatteryNet` `[5, 16, 16, 1]`, `385` parameters, `val_mae = 4.98` days (`team=21`).
4. **How does A1's `days_left` respond to `rings_per_day`?**
   For `battery_v=3.7, temp_c=28.0, wifi_rssi_dbm=-60, age_months=8`: `0->133.19`, `5->88.75`, `12->65.18`, `30->36.09` days.
5. **Does A1 see our `sram + simd` compute saving (`13.02%` vs `17.77%`)?**
   No—A1 only receives `rings_per_day` and sensor/age readings, not MCU busy time.
6. **Why is `days_left` higher on Day 2 (`142.4–306.6`) than Day 1 (`83.2–157.4`)?**
   Day 2's scene status has a newer, higher-voltage battery (`3.983 V`, `2 months`, `27.1 °C`, `-55 dBm`) vs Day 1 (`3.842 V`, `7 months`, `30.8 °C`, `-73 dBm`).
7. **What known bug exists in our A1 `Reading` schema?**
   `Reading` in `assignments/a1/app/main.py` has no `Field` range limits (Mission 3 TODO unfinished), so glitch values return HTTP 200 instead of 422.
8. **How does `hub/reply.py` prevent hallucinated replies?**
   Uses deterministic per-action templates (`HUB_LM=none`), takes `days_left` strictly from A1, and guards any optional LM output with `guard_lm_text()` (no digits, no banned identity/reassurance words).
9. **What happens to `ring`, `message`, and `urgent` when `dnd` is ON?**
   `ring` and `message` are logged and replied as `"Notification held (do not disturb is on)..."`; `urgent` always notifies (`notified=True`) and notes DND is on.
10. **What was the Day 1 vs Day 2 hub decision-to-reply latency?**
    Day 1 (`d1_hub`): `1021.9 ms` avg (`2106.4 ms` max); Day 2 (`d2_final`): `1202.5 ms` avg (`2113.4 ms` max).
11. **Why is held-out clip accuracy (`0.875` / `0.958`) different from stream recall (`0.95` / `0.85`)?**
    Held-out clips are isolated and centred; streams have sliding windows, transitions, chatter, cooldowns, and `Door` wake-up dependencies.
12. **Why did we freeze before generating Day 2?**
    To prevent tuning on test data; Day 2 measures true generalisation to an unseen day.
13. **How much does 1 action change recall on a 39–40 action day?**
    About `2.5` percentage points, so 1-action differences shouldn't be over-interpreted.
14. **Why did we choose precision over recall as our operating point?**
    A false `urgent` or false `ring` (`36–48/h` in baseline) disturbs the owner and erodes trust; our operating point achieved `0` false `urgent`s and `0.0` false wakes/h on both days (`0.97–1.00` precision).
15. **What is our deliberate improvement and its before/after effect on both days?**
    `wake_sum=1.3` (2-run probability sum for `wave`/`knock` only): Day 1 `35/39 -> 37/39` (`+5` pts); Day 2 `30/40 -> 34/40` (`+10` pts), keeping `0.0` false wakes/h.
16. **Explain one error from Day 2 (`d2_final`).**
    At `149.60 s`, `knock` onset was misclassified as `tilt (0.834, 0.885)`, causing a false `dnd` and blocking the real `knock` + `message` via `gest_cool=3.0 s`.
17. **Ignored visitor vs false `"urgent"`—which is worse?**
    False `"urgent"` bypasses DND and alarms the owner; we kept strict `need=2` for `shake` and achieved `0` false `urgent`s across both days.
18. **What does not sending raw audio protect and cost?**
    Protects household speech privacy (`1,928 B/day` vs `9.6 MB` raw audio); costs remote audio debugging when a word like `77.094 s` `"go"` is missed.
19. **Who might the synthetic-trained models fail for in real life?**
    Children/elderly voices, non-native accents, noisy streets, wheelchair/mobility-impaired visitors, or different doorbell mounting angles.
20. **How did we verify `hub/reply.py`?**
    12 unit tests in `tests/test_reply.py` covering all actions, `dnd` on/off, `held`, `days_left=None`, low-battery warning, and `guard_lm_text()`.

---

## End-to-End Trace: One Visitor From Sound/Motion to Reply (5 Questions)

1. **Step 1 — Visitor waves (`play_scene.py` -> `doorbell_system.ino`):**
   `play_scene.py` frames 6 `int16` IMU axes every 20 ms (`'M'`, 25 B) via `board_link.py:frame()`. `cmdStream()` checks `0xA5 0x5A` + CRC32 and calls `pushImu()`, which shifts `gestWin` (100×6) and every `gest_hop=15` (300 ms) calls `runModel()` -> `mlpRun()` (`sram + simd`).
2. **Step 2 — Gesture -> `"visitor"` (`door_logic.h`):**
   `Detector::step()` sees `wave` (1) meet `gest_thr=0.80` for `gest_need=2` (or `wake_sum >= 1.3`) after `gest_cool=3.0 s`. `Door::onGesture()` sets `awakeUntil = t + 6.0` and returns `A_VISITOR`. `sendFrame()` emits `'V'` (27 B) and `'C'` (20 B).
3. **Step 3 — Visitor says `"go"` (`features.h` -> `mlp.h`):**
   `play_scene.py` sends `'A'` (320 `int16` samples, 653 B) every 20 ms. `pushAudio()` buffers 480 samples, `FeaturePipeline::compute()` computes 13 MFCCs, shifts `wordWin` (49×13), and every `word_hop=5` (100 ms) calls `runModel()` -> `mlpRun()` (`ptq8`, `sram + simd`).
4. **Step 4 — `"go"` -> `"ring"` (`door_logic.h` -> `play_scene.py`):**
   `Detector::step()` confirms `"go"` (3) for `word_need=3` consecutive runs `>= 0.80`. `Door::onWord()` checks `t <= awakeUntil`, returns `A_RING`, and resets `awakeUntil = -1.0`. `sendFrame()` emits `'V'` and `'C'`; `play_scene.py:reader()` unpacks `'C'` and queues it to `hub_worker()`.
5. **Step 5 — Hub -> A1 -> Owner Reply (`hub/app.py` -> `assignments/a1` -> `hub/reply.py`):**
   `hub_worker()` posts to `hub/app.py:event()`, which merges `STATE["status"]` with `rings_per_day=STATE["visitors"]`, calls `POST http://127.0.0.1:8001/predict` (`BatteryNet`) for `days_left`, checks `STATE["dnd"]`, and calls `make_reply()` to return `"A visitor asked you to come to the door (the word \"go\"). Battery: about X days left (A1 model, Y visitors today)."`
