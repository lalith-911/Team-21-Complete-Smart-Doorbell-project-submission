// door_logic.h -- how the doorbell turns model outputs into decisions. THIS IS THE FILE TO IMPROVE.
//
// Two steps:
//   1. Detector: the models run on sliding windows many times a second. A Detector decides when a
//      run of outputs really is a word or a gesture: sure enough (thr), several runs in a row agree
//      (need), and not too soon after the last one (cool).
//   2. Door: the rules of the door. A wave or knock wakes it ("visitor"); within `awake` seconds
//      one command is taken; tilt is the owner's do-not-disturb; everything else is ignored.
//
// All the numbers live in Settings and can be changed without re-uploading:  SET word_thr=0.9
// doorbell_twin.py runs exactly this logic on your laptop, so you can try settings in seconds.
#pragma once
#include <string.h>

struct Settings {
  int   word_hop = 5;       // run the word model every N feature frames (1 frame = 20 ms)
  float word_thr = 0.80f;   // how sure (softmax probability)
  int   word_need = 3;      // this many runs in a row must agree
  float word_cool = 1.0f;   // seconds to ignore words after one is found
  int   gest_hop = 15;      // run the gesture model every N motion samples (1 sample = 20 ms)
  float gest_thr = 0.80f;
  int   gest_need = 2;
  float gest_cool = 3.0f;
  float awake = 6.0f;       // seconds the door stays awake after a visitor
  // Per-class gesture overrides (-1 = inherit gest_thr / gest_need)
  float gest_thr_wake = -1.0f;   // wave (1), knock (4)
  int   gest_need_wake = -1;
  float gest_thr_urgent = -1.0f; // shake (3)
  int   gest_need_urgent = -1;
  float gest_thr_dnd = -1.0f;    // tilt (5)
  int   gest_need_dnd = -1;
  int   gest_cool_per_class = 0; // 0 = shared lastFire, 1 = per-class lastFire
  float wake_sum = 1.3f;         // >0 = sum of last 2 probs for wake-up gestures (wave/knock)
};
static Settings S;

// SET name=value. Returns false if the name is unknown.
static bool settingsSet(const char *name, const char *val) {
  float v = atof(val);
  if (!strcmp(name, "word_hop")) S.word_hop = v < 1 ? 1 : (int)v;
  else if (!strcmp(name, "word_thr")) S.word_thr = v;
  else if (!strcmp(name, "word_need")) S.word_need = v < 1 ? 1 : (int)v;
  else if (!strcmp(name, "word_cool")) S.word_cool = v;
  else if (!strcmp(name, "gest_hop")) S.gest_hop = v < 1 ? 1 : (int)v;
  else if (!strcmp(name, "gest_thr")) S.gest_thr = v;
  else if (!strcmp(name, "gest_need")) S.gest_need = v < 1 ? 1 : (int)v;
  else if (!strcmp(name, "gest_cool")) S.gest_cool = v;
  else if (!strcmp(name, "awake")) S.awake = v;
  else if (!strcmp(name, "gest_thr_wake")) S.gest_thr_wake = v;
  else if (!strcmp(name, "gest_need_wake")) S.gest_need_wake = v < 0 ? -1 : (v < 1 ? 1 : (int)v);
  else if (!strcmp(name, "gest_thr_urgent")) S.gest_thr_urgent = v;
  else if (!strcmp(name, "gest_need_urgent")) S.gest_need_urgent = v < 0 ? -1 : (v < 1 ? 1 : (int)v);
  else if (!strcmp(name, "gest_thr_dnd")) S.gest_thr_dnd = v;
  else if (!strcmp(name, "gest_need_dnd")) S.gest_need_dnd = v < 0 ? -1 : (v < 1 ? 1 : (int)v);
  else if (!strcmp(name, "gest_cool_per_class")) S.gest_cool_per_class = v > 0 ? 1 : 0;
  else if (!strcmp(name, "wake_sum")) S.wake_sum = v;
  else return false;
  return true;
}

struct Detector {
  int ignoreA = -1, ignoreB = -1;    // classes that are never an event (_unknown/_silence, or idle)
  int wakeA = -1, wakeB = -1;        // wake-up classes eligible for wake_sum (wave, knock)
  int last = -1, run = 0;
  float lastFire = -1e9f;
  float lastFireCls[16] = {-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f,-1e9f};
  float prevP[16] = {0};
  bool hasPrev = false;
  // returns the class if this run of the model completes a detection, else -1
  int step(float t, const float *p, int n, float thr, int need, float cool,
           const float *clsThr = nullptr, const int *clsNeed = nullptr,
           int perClassCool = 0, float wakeSum = -1.0f) {
    int out = -1;
    if (wakeSum > 0.0f && hasPrev) {
      int bestW = -1; float bestS = wakeSum;
      int ws[2] = {wakeA, wakeB};
      for (int i = 0; i < 2; i++) {
        int w = ws[i];
        if (w >= 0 && w < n) {
          float s2 = prevP[w] + p[w];
          if (s2 >= bestS) { bestS = s2; bestW = w; }
        }
      }
      if (bestW >= 0) {
        float lf = perClassCool ? lastFireCls[bestW] : lastFire;
        if (t - lf >= cool - 1e-3f) {
          lastFire = t; lastFireCls[bestW] = t; run = 0; last = -1;
          out = bestW;
        }
      }
    }
    if (out < 0) {
      int k = 0;
      for (int i = 1; i < n; i++) if (p[i] > p[k]) k = i;
      float cthr = (clsThr && clsThr[k] > 0.0f) ? clsThr[k] : thr;
      int cneed = (clsNeed && clsNeed[k] > 0) ? clsNeed[k] : need;
      if (k == ignoreA || k == ignoreB || p[k] < cthr) { last = -1; run = 0; }
      else {
        run = (k == last) ? run + 1 : 1;
        last = k;
        float lf = perClassCool ? lastFireCls[k] : lastFire;
        if (run >= cneed && t - lf >= cool - 1e-3f) {
          lastFire = t; lastFireCls[k] = t; run = 0; out = k;
        }
      }
    }
    for (int i = 0; i < n && i < 16; i++) prevP[i] = p[i];
    if (out >= 0 && out < 16) prevP[out] = 0.0f;
    hasPrev = true;
    return out;
  }
};

// actions, in the order the laptop knows them
enum Action { A_NONE = -1, A_VISITOR = 0, A_RING, A_MESSAGE, A_CANCEL, A_URGENT, A_DND };
static const char *ACTION_NAMES[] = {"visitor", "ring", "message", "cancel", "urgent", "dnd"};

// word classes:    0 on, 1 off, 2 stop, 3 go, 4 _unknown, 5 _silence
// gesture classes: 0 idle, 1 wave, 2 circle, 3 shake, 4 knock, 5 tilt
struct Door {
  float awakeUntil = -1.0f;
  int onWord(float t, int w) {
    if (t > awakeUntil + 1e-3f) return A_NONE;            // asleep: a passer-by, ignore
    int a = (w == 3) ? A_RING : (w == 0) ? A_MESSAGE : (w == 1 || w == 2) ? A_CANCEL : A_NONE;
    if (a != A_NONE) awakeUntil = -1.0f;                  // one command, then sleep
    return a;
  }
  int onGesture(float t, int g) {
    if (g == 1 || g == 4) { awakeUntil = t + S.awake; return A_VISITOR; }   // wave, knock
    if (g == 5) return A_DND;                                                // tilt
    if (t > awakeUntil + 1e-3f) return A_NONE;
    int a = (g == 2) ? A_MESSAGE : (g == 3) ? A_URGENT : A_NONE;
    if (a != A_NONE) awakeUntil = -1.0f;
    return a;
  }
};
