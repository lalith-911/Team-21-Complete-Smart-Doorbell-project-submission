r"""
tests/test_reply.py -- checks hub/reply.py templates (no network, no language model).

    .venv\Scripts\python.exe -m pytest tests/test_reply.py -q      (or)      .venv\Scripts\python.exe tests/test_reply.py
"""
import os
import sys

os.environ["HUB_LM"] = "none"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hub.reply import make_reply, guard_lm_text  # noqa: E402

FORBIDDEN = ["safe", "nothing to worry", "don't worry", "friend", "family", "neighbour", "delivery",
             "stranger", "intruder", " he ", " she "]


def text(action, cause, days=52.4, visitors=3, key=None, dnd=False):
    t, src, _ = make_reply(action, cause, days, visitors, key, dnd=dnd)
    assert src == "template"
    low = f" {t.lower()} "
    for w in FORBIDDEN:
        assert w not in low, f"forbidden phrase {w!r} in: {t}"
    return t


def test_visitor():
    t = text("visitor", "gesture:knock")
    assert "Visitor detected" in t and "a knock" in t and "about 52 days left" in t and "3 visitors today" in t


def test_ring():
    t = text("ring", "word:go")
    assert "come to the door" in t and '"go"' in t and "about 52 days left" in t and "held" not in t.lower()


def test_message():
    t = text("message", "gesture:circle")
    assert "leave a message" in t and "held" not in t.lower()


def test_cancel():
    t = text("cancel", "word:stop")
    assert "cancelled" in t


def test_urgent_dnd_off():
    t = text("urgent", "gesture:shake", dnd=False)
    assert t.startswith("URGENT") and "Delivered even though" not in t


def test_urgent_dnd_on_goes_through():
    t = text("urgent", "gesture:shake", dnd=True)
    assert t.startswith("URGENT") and "Delivered even though do not disturb is on" in t and "held" not in t.lower()


def test_dnd_on():
    t = text("dnd", "gesture:tilt", key="dnd_on", dnd=True)
    assert "Do not disturb is now ON" in t and "held" in t


def test_dnd_off():
    t = text("dnd", "gesture:tilt", key="dnd_off", dnd=False)
    assert "Do not disturb is now OFF" in t


def test_ring_held_when_dnd_on():
    t = text("ring", "word:go", key="held", dnd=True)
    assert t.startswith("Notification held") and "come to the door" in t


def test_message_held_when_dnd_on():
    t = text("message", "word:on", key="held", dnd=True)
    assert t.startswith("Notification held") and "leave a message" in t


def test_battery_only_from_a1():
    assert "Battery estimate unavailable" in text("ring", "word:go", days=None)
    assert "days left" not in text("ring", "word:go", days=None)
    assert "Please charge it soon" in text("visitor", "gesture:wave", days=9.6)
    assert "Please charge it soon" not in text("visitor", "gesture:wave", days=52.4)


def test_lm_guard():
    assert guard_lm_text("A visitor asked you to come to the door.") is not None
    assert guard_lm_text("Your friend is at the door.") is None
    assert guard_lm_text("Battery has 40 days left.") is None
    assert guard_lm_text("All is safe, a visitor knocked.") is None


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns:
        f()
        print("PASS", f.__name__)
    print(f"all {len(fns)} reply tests passed")
    print("\nexample replies:")
    for a, c, k, d in [("visitor", "gesture:knock", None, False), ("ring", "word:go", None, False),
                       ("message", "gesture:circle", None, False), ("cancel", "word:off", None, False),
                       ("urgent", "gesture:shake", None, True), ("dnd", "gesture:tilt", "dnd_on", True),
                       ("ring", "word:go", "held", True), ("dnd", "gesture:tilt", "dnd_off", False)]:
        print(f"  {a:8s} key={k}: {make_reply(a, c, 52.4, 3, k, dnd=d)[0]}")
