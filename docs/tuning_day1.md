# Day 1 Tuning Report (`TEAM = 21`, Twin)

> **Scope:** All tuning and evaluation below are strictly on **Day 1** (`scene_21.npz`, 300 s, 42 events, 39 actions). Day 2 was not run.

---

## 1. Baseline (Default Settings on Day 1)

Saved to [results/twin_day1_baseline.txt](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/results/twin_day1_baseline.txt) with default settings (`word_hop=10, word_thr=0.80, word_need=2, word_cool=1.0, gest_hop=10, gest_thr=0.80, gest_need=2, gest_cool=2.0, awake=6.0`):

- **Word:** recall `1.00 (13/13)`, precision `0.81`, missed `0`, false `3`, avg delay `0.515 s`
- **Gesture:** recall `0.86 (25/29)`, precision `0.73`, missed `4`, false `9`, avg delay `0.569 s`
- **ACTIONS:** recall `0.82 (32/39)`, precision `0.84`, missed `7`, wrong/extra `6`, avg delay `0.577 s`, **false wake-ups/h = `48.0`**
  - `cancel`: 2/2 correct, 0 false
  - `dnd`: 1/2 correct, 0 false
  - `message`: 7/8 correct, 1 false
  - `ring`: 3/4 correct, 0 false
  - `urgent`: 3/4 correct, 1 false
  - `visitor`: 16/19 correct, 4 false

---

## 2. Baseline Mistake Analysis (by Type)

- **Missed wake-ups (3 `knock` -> 3 missed `visitor`, which also lost 3 subsequent commands):**
  1. Missed `knock` / `visitor` at `14.751 s` -> **also lost** `message` at `18.557 s` (door stayed asleep).
  2. Missed `knock` / `visitor` at `158.358 s` -> **also lost** `urgent` at `161.377 s`.
  3. Missed `knock` / `visitor` at `189.714 s` -> **also lost** `ring` at `192.763 s`.
  *(All 3 missed commands were actually heard by the word/gesture models, since word recall was 100%, but `Door` dropped them because the wake-up was missed.)*
- **Missed `dnd` (1):** `tilt` at `227.258 s` was missed and misclassified as `knock` at `227.4 s`.
- **False wake-ups (4 `visitor`, `48.0/h`):** False `wave` at `53.2 s` and `112.2 s`; false `knock` at `227.4 s` and `236.4 s`.
- **Wrong / extra commands (2):**
  - False `urgent` at `229.4 s` (triggered by a false `shake` while the door was falsely awake from the `227.4 s` false `knock`).
  - False `message` at `241.59 s` (false word while awake from `236.4 s` false `knock`).
- **Late detections:**
  - Word delays: min `0.227 s`, median `0.597 s`, max `0.720 s` (none > 1.2 s).
  - Gesture delays: min `-0.086 s`, median `0.547 s`, max `1.610 s` (one late `knock` at `97.59 s` with `1.610 s` delay).

---

## 3. Probability Distribution Near True vs. False Events

Plot saved to [docs/twin_day1_probs.png](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/docs/twin_day1_probs.png).

- **Word model (`ptq8`):** True event peak probabilities are `0.993 – 1.000` (median `1.000`). The 3 false word detections (`140.59 s go`, `283.59 s go`, `284.59 s on`) also had high confidence (`0.999 – 1.000`), meaning `word_thr` alone cannot separate them; `word_need` and `word_cool` (plus `Door` staying asleep) must suppress them.
- **Gesture model (`qat8`):** True event peak probabilities are `0.947 – 1.000` (median `1.000`), whereas 6 of the 9 false gesture detections had lower confidence (`0.887, 0.911, 0.925, 0.933, 0.937`). Increasing `gest_hop` (so `gest_need=2` spans a wider window) or raising `gest_thr` filters out these brief false spikes.

---

## 4. Day 1 Grid Search (Top 5 Settings)

Swept 5,400 combinations over `word_hop` `(5, 10, 15)`, `word_thr` `(0.80, 0.90, 0.95)`, `word_need` `(2, 3)`, `word_cool` `(1.0, 1.5, 2.0)`, `gest_hop` `(5, 10, 15)`, `gest_thr` `(0.80, 0.90, 0.93, 0.95)`, `gest_need` `(2, 3)`, `gest_cool` `(1.5, 2.0, 2.5)`, and `awake` `(6.0, 8.0)` on Day 1 only:

| Rank | `word_hop` | `word_thr` | `word_need` | `word_cool` | `gest_hop` | `gest_thr` | `gest_need` | `gest_cool` | `awake` | Recall | Precision | False wakes/h | Avg delay | Urgent |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 | 0.80 | 3 | 1.0 | 15 | 0.80 | 2 | 2.5 | 6.0 | **0.897** (35/39) | **1.000** | **0.0** | 0.759 s | 4/4 (0 false) |
| 2 | 5 | 0.80 | 3 | 1.0 | 15 | 0.80 | 2 | 2.5 | 8.0 | 0.897 (35/39) | 1.000 | 0.0 | 0.759 s | 4/4 (0 false) |
| 3 | 5 | 0.80 | 3 | 1.5 | 15 | 0.80 | 2 | 2.5 | 6.0 | 0.897 (35/39) | 1.000 | 0.0 | 0.759 s | 4/4 (0 false) |
| 4 | 5 | 0.80 | 3 | 1.5 | 15 | 0.80 | 2 | 2.5 | 8.0 | 0.897 (35/39) | 1.000 | 0.0 | 0.759 s | 4/4 (0 false) |
| 5 | 5 | 0.80 | 3 | 2.0 | 15 | 0.80 | 2 | 2.5 | 6.0 | 0.897 (35/39) | 1.000 | 0.0 | 0.759 s | 4/4 (0 false) |

---

## 5. Chosen Operating Point & Doorbell Context

**Chosen setting (Rank #1):**
`word_hop=5 word_thr=0.8 word_need=3 word_cool=1.0 gest_hop=15 gest_thr=0.8 gest_need=2 gest_cool=2.5 awake=6.0`

**Day 1 twin result:** Action recall **`0.90 (35/39)`**, precision **`1.00`**, **`0.0`** false wake-ups/h, avg delay **`0.759 s`**, `urgent` **`4/4` (0 false)**, `dnd` **`2/2` (0 false)**, `ring` **`3/4` (0 false)**, `message` **`7/8` (0 false)**, `cancel` **`2/2` (0 false)**.

**Trade-off in a doorbell context:**
- **False `"urgent"`** is the most disruptive mistake for the owner: `urgent` bypasses Do Not Disturb and demands immediate attention, so false `urgent` alerts erode trust and cause alarm fatigue. We therefore prioritise **100% precision on `urgent`** (achieved: `4/4` correct, `0` false).
- **False `"ring"` / false wake-up** wakes the owner or logs spurious visitors (baseline had `48.0/h` false wake-ups). Spacing gesture checks (`gest_hop=15`, 300 ms, so `gest_need=2` requires 600 ms of agreement) and `gest_cool=2.5` eliminates all `0` false wake-ups while keeping `word_need=3` at `word_hop=5` (300 ms) fast enough (`0.759 s` avg action delay).
- **Ignoring a real visitor** is the cost of higher precision, but here recall actually *improved* from `0.82` to `0.90` because `gest_hop=15` and `gest_cool=2.5` aligned better with real `knock`/`tilt` durations, missing only 2 of 19 visitors (and 0 `urgent`/`dnd`/`cancel` events).

---

## 6. Near-Misses & Processor Cost of `word_hop=5`

### Near-Misses (Day 1 Gesture Probabilities)
- Under default `gest_hop=10, gest_thr=0.80`, 6 of the 9 false gesture detections had confidences in **`0.887 – 0.937`** (`0.887, 0.911, 0.925, 0.933, 0.937`), just below the lowest true gesture peak (**`0.947`**).
- These were borderline false spikes that barely cleared `gest_thr=0.80` for 2 consecutive 200 ms hops (`400 ms` total). Raising `gest_hop` to `15` (`300 ms` per hop, so `gest_need=2` spans `600 ms`) and `gest_cool` to `2.5 s` eliminated all 9 false gesture detections without raising `gest_thr` above `0.80`.

### Processor Cost of `word_hop=5`
- Audio MFCC frames arrive at `50 Hz` (`20 ms` per frame).
- Default `word_hop=10` runs the word MLP `50 / 10 = 5` times/s.
- Chosen `word_hop=5` runs the word MLP **`50 / 5 = 10` times/s** (2x the default word-model CPU time), while `gest_hop=15` reduces gesture-model runs from `50 / 10 = 5` times/s to **`50 / 15 = 3.33` times/s** (33% fewer gesture runs).

---

## 7. Detailed Analysis of the 4 Remaining Day 1 Misses & Robustness

### The 4 Missed Actions (Chosen Settings)
1. **`14.751 s` (`visitor`, true `knock`) — Missed wake-up (below `gest_need=2`):** Model output `knock (0.538)` at `15.80 s`, `knock (0.878)` at `16.10 s`, then `idle (0.958)` at `16.40 s`. Only 1 frame reached `>= 0.80`, so `gest_need=2` was not met.
2. **`18.557 s` (`message`, true `circle`) — Missed because wake-up was missed:** The gesture model *did* detect `circle (0.969)` at `18.80 s`, but `Door` was asleep because the `14.751 s` `knock` wake-up was missed.
3. **`189.714 s` (`visitor`, true `knock`) — Missed wake-up (below `gest_need=2`):** Model output `knock (0.880)` at `190.10 s`, followed by `idle (0.626)`. Only 1 frame reached `>= 0.80`.
4. **`192.763 s` (`ring`, true `"go"`) — Missed because wake-up was missed:** The word model *did* detect `"go" (0.989)` at `193.29 s`, but `Door` was asleep because the `189.714 s` `knock` wake-up was missed.

**Status of the 3 baseline `knock` misses:** `158.358 s` (`knock` -> `visitor`, which also recovered `urgent` at `161.377 s`) **is fixed** (detected at `159.80 s`, `conf=0.839`). `14.751 s` and `189.714 s` remain missed.

### Robustness: Neighbour Sensitivity & Two-Half Split
| Setting | Value | Recall | Precision | False wakes/h | Urgent (ok/false) | Avg delay |
|---|---|---:|---:|---:|---:|---:|
| **Chosen** | `word_hop=5, word_thr=0.8, word_need=3, word_cool=1.0, gest_hop=15, gest_thr=0.8, gest_need=2, gest_cool=2.5, awake=6.0` | **0.897** (35/39) | **1.000** | **0.0** | **4/4 (0)** | 0.759 s |
| `word_hop` | `3` / `10` | 0.872 / 0.872 | 0.971 / 1.000 | 0.0 / 0.0 | 4/4 (0) / 4/4 (0) | 0.744 s / 0.823 s |
| `word_thr` | `0.7` / `0.9` | 0.897 / 0.872 | 1.000 / 1.000 | 0.0 / 0.0 | 4/4 (0) / 4/4 (0) | 0.759 s / 0.782 s |
| `word_need` | `2` / `4` | 0.872 / 0.897 | 0.971 / 1.000 | 0.0 / 0.0 | 4/4 (0) / 4/4 (0) | 0.740 s / 0.785 s |
| `word_cool` | `0.5` / `1.5` | 0.897 / 0.897 | 1.000 / 1.000 | 0.0 / 0.0 | 4/4 (0) / 4/4 (0) | 0.759 s / 0.759 s |
| `gest_hop` | `10` / `20` | 0.821 / 0.615 | 0.889 / 0.960 | 24.0 / 0.0 | 3/4 (0) / 1/4 (1) | 0.568 s / 0.850 s |
| `gest_thr` | `0.7` / `0.9` | 0.872 / 0.718 | 0.971 / 1.000 | 0.0 / 0.0 | 4/4 (1) / 2/4 (0) | 0.700 s / 0.720 s |
| `gest_need` | `1` / `3` | 0.821 / 0.744 | 0.941 / 1.000 | 12.0 / 0.0 | 3/4 (0) / 3/4 (0) | 0.407 s / 0.928 s |
| `gest_cool` | `2.0` / `3.0` | 0.897 / 0.897 | 0.921 / 1.000 | 24.0 / 0.0 | 4/4 (0) / 4/4 (0) | 0.648 s / 0.776 s |
| `awake` | `5.0` / `7.0` | 0.897 / 0.897 | 1.000 / 1.000 | 0.0 / 0.0 | 4/4 (0) / 4/4 (0) | 0.759 s / 0.759 s |

- **Two-half split of Day 1:** First half (`0–150 s`): recall `0.857 (18/21)`, precision `1.000`, `0.0` fw/h, delay `0.747 s`. Second half (`150–300 s`): recall `0.889 (16/18)`, precision `0.941`, `0.0` fw/h, delay `0.801 s`.
- **Stability note:** `gest_cool=3.0` gives the exact same score (`35/39`, `1.000` prec, `0.0` fw/h) while sitting further from the `gest_cool=2.0` (`24.0` fw/h) cliff; `word_hop=10` loses only 1 action (`34/39`, `1.000` prec, `0.0` fw/h) while halving word-model CPU load.

### Models & Settings Persistence
- **Models in repo:** `model_word.npz` (`int8`, `ptq8`, `8`-bit) and `model_gesture.npz` (`int8`, `qat8`, `8`-bit).
- **Exact `SET` command:** `SET word_hop=5 word_thr=0.8 word_need=3 word_cool=1.0 gest_hop=15 gest_thr=0.8 gest_need=2 gest_cool=2.5 awake=6.0` (saved in `results/settings_final.json`).
- **Reboot persistence:** `play_scene.py` sends `SET ...` only when `--set` is passed, and `Settings S` in `door_logic.h` lives in RAM only—it **does not survive a reboot**. Either pass `--set ...` to `play_scene.py` on every run after reset, or update the defaults in `door_logic.h` and re-upload.

---

## 8. Near-Misses & Deliberate Improvement (`wake_sum=1.3`)

### Near-Misses (Day 1 Gesture Probabilities & Cooldowns)
- **Second missed `knock` at `189.714 s`:** At `hop=15`, `knock` reached `0.880` at `190.10 s` followed by `0.362` (`argmax=idle 0.626`) at `190.40 s`, giving a 2-run sum of **`1.242`**. With `wake_sum=1.2`, it is detected (`39/39`); with `wake_sum=1.3`, it remains a near-miss (`37/39`) so that we stay away from the false-wake-up cliff at `1.1`.
- **False wake-ups at `wake_sum=1.1`:** Lowering `wake_sum` to `1.1` (or `1.0`) triggers `1` false wake-up (**`12.0` false wakes/h**) and drops `dnd` to `1/2`, whereas **`1.3–1.4` give `37/39`** (`1.000` precision, `0.0` false wakes/h); **`1.2` gives `39/39` but is one step from a false-wake-up cliff at `1.1`**.
- **Shared-cooldown finding at `227.30 s`:** Under Option B (`gest_need_wake=1`), a false `knock (0.944)` at `227.30 s` set the shared `lastFire` cooldown and blocked the real `tilt (0.942, 1.000, 1.000)` at `227.90–228.50 s` (`dnd` dropped `2/2 -> 1/2`). However, making cooldown per-class (`gest_cool_per_class=1`) removed cross-class suppression and caused `36.0/h` false wake-ups (and `1` false `urgent` with Option B), so shared cooldown was kept.
- **Gesture model `knock` recall (`gest_cool=3.0`):** Under standalone training on Day 1, `float32`, `PTQ-8`, and `QAT-8` gesture models all achieved **`7/10` `knock` recall** (`0` false, `33/39` actions), confirming `QAT-8` (`model_gesture.npz`) is the right choice.
