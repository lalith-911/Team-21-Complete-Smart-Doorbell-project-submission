# Frozen Configuration (`TEAM = 21`)

- **Frozen at:** 2026-12-19 04:04 IST (before Day 2 evaluation; no changes to models, settings, `door_logic.h`, `doorbell_twin.py`, placement, or kernel after this point).
- **Word model:** `model_word.npz` (`int8`, `ptq8`, `8`-bit, `637 -> 64 -> 32 -> 6`, `43,416` B)
- **Gesture model:** `model_gesture.npz` (`int8`, `qat8`, `8`-bit, `600 -> 64 -> 32 -> 6`, `41,048` B)
- **Placement & Kernel:** `PLACE word sram`, `PLACE gesture sram`, `KERNEL word simd`, `KERNEL gesture simd`
- **Final `SET` line:**
  ```
  SET word_hop=5 word_thr=0.8 word_need=3 word_cool=1.0 gest_hop=15 gest_thr=0.8 gest_need=2 gest_cool=3.0 awake=6.0 wake_sum=1.3
  ```
- **SHA-256 hashes (sketch as uploaded):**
  - `doorbell_system/doorbell_system.ino`: `B3B6AF8484F6C8E93016516DB075CE94486FB520179FD4DD80ECB63E62E35A2A`
  - `doorbell_system/word_model.h`: `49192FDD9B813C119AB3E0C05F47A6C06D5F1DC576A45A77E133882387FA96CE`
  - `doorbell_system/gesture_model.h`: `FE1D3999A2AAAF775FB803144A1EB2D1A54CCC089F43FFD001C4989F15EA7F0D`
  - `doorbell_system/door_logic.h`: `2A4B04216D634006F36E32728300AF6B7ADC70B40182E8DE9FBBB18A41C7197B`
