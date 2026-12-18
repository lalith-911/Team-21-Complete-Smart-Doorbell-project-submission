"""
doorbell_twin.py -- the doorbell's logic, run on your laptop. A "digital twin" of the board.

    python doorbell_twin.py --team 7 --word model_word.npz --gesture model_gesture.npz
    python doorbell_twin.py --team 7 --word model_word.npz --gesture model_gesture.npz --set word_thr=0.9 word_need=3

It runs the same steps as the sketch, on the same scene, with the same settings, and writes
twin_07.json, which score_scene.py scores exactly like a board run. Use it to try settings in
seconds; then SET the ones you choose on the board and confirm them there. The board is what
you demo and what you measure: the twin cannot tell you time, memory or anything about the chip.

The settings (the same names as the board's SET command):
    word_hop     run the word model every this many feature frames (1 frame = 20 ms)
    word_thr     how sure the word model must be (0..1, after softmax)
    word_need    how many runs in a row must agree before a word counts
    word_cool    seconds to ignore new words after one is found
    gest_hop     run the gesture model every this many motion samples (1 sample = 20 ms)
    gest_thr, gest_need, gest_cool     the same, for gestures
    awake        seconds the doorbell stays awake after a visitor wakes it
"""
import argparse
import json

import numpy as np

from features import features
from door_scene import WORD_ACTION, GESTURE_ACTION
from team_audio import CLASSES as WORDS
from team_motion import GESTURES

DEFAULTS = dict(word_hop=5, word_thr=0.80, word_need=3, word_cool=1.0,
                gest_hop=15, gest_thr=0.80, gest_need=2, gest_cool=3.0, awake=6.0,
                gest_thr_wake=-1.0, gest_need_wake=-1,
                gest_thr_urgent=-1.0, gest_need_urgent=-1,
                gest_thr_dnd=-1.0, gest_need_dnd=-1,
                gest_cool_per_class=0, wake_sum=1.3)
FS, WIN, HOP, NFFT, MELS, MFCC = 16000, 480, 320, 512, 40, 13
FRAMES = 49


class Model:
    """Runs a saved .npz (float or int8) exactly like the board's mlp runtime."""
    def __init__(self, path):
        d = np.load(path)
        self.kind, self.mu, self.sd = str(d["kind"]), d["mu"].astype(np.float32), d["sd"].astype(np.float32)
        n = 0
        while f"W{n}" in d or f"Wq{n}" in d: n += 1
        if self.kind == "float":
            self.P = [(d[f"W{i}"].astype(np.float32), d[f"b{i}"].astype(np.float32)) for i in range(n)]
        else:
            self.L = [dict(Wq=d[f"Wq{i}"], bq=d[f"bq{i}"], w_scale=float(d[f"w_scale{i}"]), in_scale=float(d[f"in_scale{i}"])) for i in range(n)]

    def __call__(self, raw):
        """raw: (frames, channels) as the board holds it. Returns softmax probabilities."""
        c = len(self.mu)
        x = ((raw.astype(np.float32) - self.mu) / self.sd).reshape(1, -1)
        if self.kind == "float":
            h = x
            for i, (W, b) in enumerate(self.P):
                h = h @ W.T + b
                if i < len(self.P) - 1: h = np.maximum(h, 0)
            s = h[0]
        else:
            L = self.L
            h = np.clip(np.floor(x / np.float32(L[0]["in_scale"]) + np.float32(0.5)), -127, 127).astype(np.int32)
            for i, l in enumerate(L):
                acc = h @ l["Wq"].T.astype(np.int32) + l["bq"]
                if i < len(L) - 1:
                    M = np.float32(l["in_scale"] * l["w_scale"] / L[i + 1]["in_scale"])
                    h = np.clip(np.floor(acc.astype(np.float32) * M + np.float32(0.5)), 0, 127).astype(np.int32)
                else:
                    s = (acc.astype(np.float32) * np.float32(l["in_scale"] * l["w_scale"]))[0]
        e = np.exp(s - s.max())
        return e / e.sum()


class Detector:
    """Sliding-window detection with a threshold, agreement in a row, and a cool-down."""
    def __init__(self, labels, ignore, thr, need, cool, cls_thr=None, cls_need=None,
                 per_class_cool=False, wake_labels=(), wake_sum=-1.0):
        self.labels, self.ignore, self.thr, self.need, self.cool = labels, ignore, thr, need, cool
        self.cls_thr, self.cls_need = cls_thr or {}, cls_need or {}
        self.per_class_cool = bool(per_class_cool)
        self.wake_idx = [labels.index(w) for w in wake_labels if w in labels]
        self.wake_sum = float(wake_sum)
        self.last, self.run, self.last_fire = None, 0, -1e9
        self.last_fire_cls = {lab: -1e9 for lab in labels}
        self.prev_p = None

    def step(self, t, p):
        out = None
        if self.wake_sum > 0.0 and self.prev_p is not None and self.wake_idx:
            best_w, best_s = None, self.wake_sum
            for w in self.wake_idx:
                s2 = float(self.prev_p[w]) + float(p[w])
                if s2 >= best_s:
                    best_s, best_w = s2, w
            if best_w is not None:
                lab = self.labels[best_w]
                lf = self.last_fire_cls[lab] if self.per_class_cool else self.last_fire
                if t - lf >= self.cool - 1e-3:
                    self.last_fire = t
                    self.last_fire_cls[lab] = t
                    self.run, self.last = 0, None
                    out = (lab, float(p[best_w]))
        if out is None:
            k = int(np.argmax(p)); lab = self.labels[k]
            cthr = self.cls_thr[lab] if self.cls_thr.get(lab, -1.0) > 0.0 else self.thr
            cneed = int(self.cls_need[lab]) if self.cls_need.get(lab, -1) > 0 else self.need
            if lab in self.ignore or p[k] < cthr:
                self.last, self.run = None, 0
            else:
                self.run = self.run + 1 if lab == self.last else 1
                self.last = lab
                lf = self.last_fire_cls[lab] if self.per_class_cool else self.last_fire
                if self.run >= cneed and t - lf >= self.cool - 1e-3:   # 1 ms tolerance, as on the board
                    self.last_fire = t
                    self.last_fire_cls[lab] = t
                    self.run = 0
                    out = (lab, float(p[k]))
        self.prev_p = p.copy()
        if out is not None:
            self.prev_p[self.labels.index(out[0])] = 0.0
        return out


class Door:
    """The rules of the door: wake, one command, sleep."""
    def __init__(self, awake):
        self.awake, self.until = awake, -1.0

    def on_event(self, t, kind, lab):
        if kind == "gesture" and lab in ("wave", "knock"):
            self.until = t + self.awake
            return "visitor"
        if kind == "gesture" and lab == "tilt":
            return "dnd"
        if t <= self.until + 1e-3:
            act = WORD_ACTION.get(lab) if kind == "word" else GESTURE_ACTION.get(lab)
            if act:
                self.until = -1.0
                return act
        return None


def run_twin(team, word_path, gest_path, settings, audio, imu):
    S = dict(DEFAULTS, **settings)
    wm, gm = Model(word_path), Model(gest_path)
    mf = features(audio.astype(np.float32) / 32767, FS, WIN, HOP, NFFT, MELS, MFCC).astype(np.float32)
    wd = Detector(WORDS, ("_unknown", "_silence"), S["word_thr"], int(S["word_need"]), S["word_cool"])
    g_cls_thr = {"wave": S["gest_thr_wake"], "knock": S["gest_thr_wake"], "shake": S["gest_thr_urgent"], "tilt": S["gest_thr_dnd"]}
    g_cls_need = {"wave": S["gest_need_wake"], "knock": S["gest_need_wake"], "shake": S["gest_need_urgent"], "tilt": S["gest_need_dnd"]}
    gd = Detector(GESTURES, ("idle",), S["gest_thr"], int(S["gest_need"]), S["gest_cool"],
                  g_cls_thr, g_cls_need, S["gest_cool_per_class"], ("wave", "knock"), S["wake_sum"])
    door = Door(S["awake"])
    timeline = []
    for j in range(FRAMES - 1, len(mf), int(S["word_hop"])):
        timeline.append(((j * HOP + WIN) / FS, "word", j))
    for j in range(100 - 1, len(imu), int(S["gest_hop"])):
        timeline.append(((j + 1) / 50.0, "gesture", j))
    timeline.sort(key=lambda x: x[0])
    events, actions = [], []
    for t, kind, j in timeline:
        if kind == "word": hit = wd.step(t, wm(mf[j - FRAMES + 1:j + 1]))
        else: hit = gd.step(t, gm(imu[j - 99:j + 1]))
        if hit:
            events.append(dict(t=round(t, 3), kind=kind, label=hit[0], conf=round(hit[1], 3)))
            act = door.on_event(t, kind, hit[0])
            if act: actions.append(dict(t=round(t, 3), action=act))
    return dict(team=team, source="twin", settings=S, events=events, actions=actions)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", type=int, required=True)
    ap.add_argument("--word", required=True)
    ap.add_argument("--gesture", required=True)
    ap.add_argument("--set", nargs="*", default=[], help="name=value ...")
    ap.add_argument("--day", type=int, default=1)
    a = ap.parse_args()
    settings = {k: float(v) for k, v in (s.split("=") for s in a.set)}
    for k in settings:
        if k not in DEFAULTS: raise SystemExit(f"unknown setting {k}; choose from {', '.join(DEFAULTS)}")
    from door_scene import scene_name
    name = scene_name(a.team, a.day)
    sc = np.load(f"{name}.npz")
    run = run_twin(a.team, a.word, a.gesture, settings, sc["audio"], sc["imu"])
    run["day"] = a.day
    out = f"twin_{name[6:]}.json"
    json.dump(run, open(out, "w"), indent=1)
    from score_scene import score, show
    show(score(run, json.load(open(f"{name}_truth.json"))))
    print(f"saved {out}")


if __name__ == "__main__":
    main()
