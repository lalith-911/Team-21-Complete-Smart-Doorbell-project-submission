"""
tests/test_logic_parity.py -- compile doorbell_system/door_logic.h with g++ and verify
100% detection and action parity against doorbell_twin.py on Day 1 probabilities.
"""
import os
import subprocess
import tempfile
import numpy as np

from doorbell_twin import Model, run_twin, FS, WIN, HOP, NFFT, MELS, MFCC, FRAMES, DEFAULTS
from features import features
from team_audio import CLASSES as WORDS
from team_motion import GESTURES

ACTIONS = ["visitor", "ring", "message", "cancel", "urgent", "dnd"]

CPP_HARNESS = r"""
#include <cstdio>
#include <cstdlib>
#include "door_logic.h"

int main() {
  Detector wordDet, gestDet;
  wordDet.ignoreA = 4; wordDet.ignoreB = 5;
  gestDet.ignoreA = 0; gestDet.wakeA = 1; gestDet.wakeB = 4;
  Door door;

  char kind;
  float t, p[6];
  while (scanf(" %c %f %f %f %f %f %f %f", &kind, &t, &p[0], &p[1], &p[2], &p[3], &p[4], &p[5]) == 8) {
    int cls = -1;
    int a = -1;
    if (kind == 'W') {
      cls = wordDet.step(t, p, 6, S.word_thr, S.word_need, S.word_cool);
      if (cls >= 0) a = door.onWord(t, cls);
    } else {
      float gThr[6] = {-1, S.gest_thr_wake, -1, S.gest_thr_urgent, S.gest_thr_wake, S.gest_thr_dnd};
      int gNeed[6] = {-1, S.gest_need_wake, -1, S.gest_need_urgent, S.gest_need_wake, S.gest_need_dnd};
      cls = gestDet.step(t, p, 6, S.gest_thr, S.gest_need, S.gest_cool, gThr, gNeed, S.gest_cool_per_class, S.wake_sum);
      if (cls >= 0) a = door.onGesture(t, cls);
    }
    if (cls >= 0) {
      printf("V %.3f %c %d %.3f\n", t, kind, cls, p[cls]);
      if (a >= 0) printf("C %.3f %d\n", t, a);
    }
  }
  return 0;
}
"""


def main():
    sc = np.load("scene_21.npz")
    audio, imu = sc["audio"], sc["imu"]
    twin_run = run_twin(21, "model_word.npz", "model_gesture.npz", {}, audio, imu)

    wm, gm = Model("model_word.npz"), Model("model_gesture.npz")
    mf = features(audio.astype(np.float32) / 32767, FS, WIN, HOP, NFFT, MELS, MFCC).astype(np.float32)

    timeline = []
    for j in range(FRAMES - 1, len(mf), int(DEFAULTS["word_hop"])):
        timeline.append(((j * HOP + WIN) / FS, "W", wm(mf[j - FRAMES + 1:j + 1])))
    for j in range(99, len(imu), int(DEFAULTS["gest_hop"])):
        timeline.append(((j + 1) / 50.0, "G", gm(imu[j - 99:j + 1])))
    timeline.sort(key=lambda x: x[0])

    with tempfile.TemporaryDirectory() as td:
        cpp_path = os.path.join(td, "harness.cpp")
        exe_path = os.path.join(td, "harness.exe" if os.name == "nt" else "harness")
        with open(cpp_path, "w") as f:
            f.write(CPP_HARNESS)
        subprocess.run(["g++", "-O2", "-std=c++17", "-Idoorbell_system", cpp_path, "-o", exe_path], check=True)

        stdin_lines = [f"{k} {t:.6f} " + " ".join(f"{float(v):.9g}" for v in p) for t, k, p in timeline]
        res = subprocess.run([exe_path], input="\n".join(stdin_lines) + "\n", text=True, capture_output=True, check=True)

    cpp_events, cpp_actions = [], []
    for line in res.stdout.splitlines():
        parts = line.split()
        if parts[0] == "V":
            t, k, cls = float(parts[1]), parts[2], int(parts[3])
            kind = "word" if k == "W" else "gesture"
            lab = (WORDS if k == "W" else GESTURES)[cls]
            cpp_events.append((round(t, 3), kind, lab))
        elif parts[0] == "C":
            t, act = float(parts[1]), ACTIONS[int(parts[2])]
            cpp_actions.append((round(t, 3), act))

    twin_events = [(e["t"], e["kind"], e["label"]) for e in twin_run["events"]]
    twin_actions = [(a["t"], a["action"]) for a in twin_run["actions"]]

    print(f"Twin: {len(twin_events)} events, {len(twin_actions)} actions")
    print(f"C++ : {len(cpp_events)} events, {len(cpp_actions)} actions")

    mismatches = 0
    if twin_events != cpp_events:
        mismatches += 1
        print("EVENT MISMATCH!")
        print("  Only in twin:", set(twin_events) - set(cpp_events))
        print("  Only in C++ :", set(cpp_events) - set(twin_events))
    if twin_actions != cpp_actions:
        mismatches += 1
        print("ACTION MISMATCH!")
        print("  Only in twin:", set(twin_actions) - set(cpp_actions))
        print("  Only in C++ :", set(cpp_actions) - set(twin_actions))

    assert mismatches == 0, "Parity check failed!"
    print("PARITY CHECK PASSED: 100% identical detections and actions between door_logic.h (C++) and doorbell_twin.py (Python).")


if __name__ == "__main__":
    main()
