# Day 2 Evaluation Report (`TEAM = 21`, Frozen)

> **Scope:** Unseen Day 2 (`scene_21_day2.npz`, 300 s, 41 events, 40 actions), evaluated **unchanged** after the Day 1 freeze.

---

## 1. Twin vs. Board Results (Day 2)

| Configuration | Source | Recall | Precision | False wakes/h | Urgent (ok/false) | DND (ok/false) | Avg delay |
|---|---|---:|---:|---:|---:|---:|---:|
| **`d2_baseline`** (original kit, `flash + c`) | Twin / Board | 0.80 (32/40) | 0.91 | 36.0 | 2/4 (0) | 3/3 (0) | 0.458 s |
| **`d2_tuned`** (`wake_sum=0`, `sram + simd`) | Twin / Board | 0.75 (30/40) | 0.97 | 0.0 | 3/4 (0) | 3/3 (1) | 0.633 s |
| **`d2_final`** (`wake_sum=1.3`, `sram + simd`, + hub) | Twin / Board | **0.85 (34/40)** | **0.97** | **0.0** | **3/4 (0)** | **3/3 (1)** | **0.603 s** |

All three board runs (`run_21_day2_d2_baseline.json`, `run_21_day2_d2_tuned.json`, `run_21_day2_d2_final.json`) were **VALID**.

### Twin vs. Board Differences
- **`d2_baseline`:** `50/50` events, `35/35` actions — only a 1 ms float-truncation timestamp difference on `tilt` -> `dnd` (`65.200 s` twin vs `65.199 s` board).
- **`d2_tuned`:** `42/42` events, `31/31` actions — **0 action diffs**; only `conf=1.0` (twin) vs `0.999` (board) on `120.5 s` `knock`.
- **`d2_final`:** `44/44` events, `35/35` actions — **0 action diffs**; only `conf=1.0` (twin) vs `0.999` (board) on `120.5 s` `knock`.

---

## 2. Every Mistake & Near-Miss in `d2_final`

### Missed Actions (6)
1. **`1.705 s` (`visitor`, true `knock`):** A false `circle` (`0.809` at `2.00 s`, `0.953` at `2.30 s`) fired first at `2.30 s` and started `gest_cool=3.0 s`, blocking the real `knock` (`0.931, 0.999, 1.000, 0.974` at `2.60–3.50 s`).
2. **`5.943 s` (`message`, true `circle`):** The gesture model *detected* `circle` (`0.991` at `6.20 s`, `0.930` at `6.50 s`), but `Door` was asleep because the `1.705 s` wake-up was blocked.
3. **`77.094 s` (`ring`, true `"go"`):** Word model output `"go" (0.934)` at `77.19 s`, `"go" (0.713)` at `77.29 s` (`< word_thr=0.80`), `"go" (0.985)` at `77.39 s`, then `"on" (0.857)` at `77.49 s` — never reached `word_need=3` consecutive `"go"` frames `>= 0.80`.
4. **`149.295 s` (`visitor`, true `knock`):** At `149.30–149.60 s`, the model misclassified the onset of `knock` as `tilt (0.834, 0.885)`, firing a false `dnd` at `149.60 s` and starting `gest_cool=3.0 s`, which blocked `knock (0.975, 0.998)` at `151.10–151.40 s`.
5. **`151.868 s` (`message`, true `circle`):** `circle` *was detected* (`0.998` at `152.30–152.60 s`), but `Door` was asleep because `149.295 s` was blocked.
6. **`199.054 s` (`urgent`, true `shake`):** Gesture model output `shake (0.692)` at `199.70 s` (`< 0.80`) then `shake (0.948)` at `200.00 s` (only 1 frame `>= 0.80`), and `200.00 - 197.90 = 2.10 s < gest_cool=3.0 s` from the preceding `knock` wake-up.

### False Actions (1) & False Events
- **False `dnd` at `149.600 s`:** Misclassification of `knock` onset as `tilt (0.834, 0.885)`.
- **False word events (3, all ignored while `Door` was asleep):** `97.59 s go`, `159.39 s on`, `238.39 s off`.
- **False gesture events (4):** `2.3 s circle`, `68.3 s shake` (asleep), `135.5 s shake` (asleep), `149.6 s tilt` (`dnd`).

### Near-Misses
- `77.094 s` `"go"` missed `word_thr=0.80` on a single middle frame (`0.713` between `0.934` and `0.985`).
- `199.054 s` `shake` (`0.692` then `0.948`) missed `gest_thr=0.80` on the first frame and fell inside the `3.0 s` cooldown after `197.90 s` `knock`.

---

## 3. Honest Assessment of `wake_sum=1.3` on Day 2
- `wake_sum=1.3` **genuinely helped on unseen Day 2**: it raised action recall from **`30/40 (0.75)`** (`d2_tuned`) to **`34/40 (0.85)`** (`d2_final`), a **+4 action (+10 percentage point)** gain—well above a 1-action fluctuation—while keeping **`0.0` false wake-ups/h**, **`0.97` precision**, and **`3/4` urgent (`0` false)**. It also outperformed `d2_baseline` (`32/40`, `0.80`, `36.0` false wakes/h).

---

## 4. Hub Metrics (`run_21_day2_d2_final.json`)
- **Status:** **VALID**
- **Replies:** `35` replies, **`1202.5 ms`** average (`1203 ms` printed), **`2113.4 ms`** max (`2113 ms` printed)
- **`days_left` range:** **`142.4 – 306.6`** (`321.7` at start of day)
- **DND held notifications:** `3` (`ring`/`message` held while DND was ON; `urgent` delivered)
