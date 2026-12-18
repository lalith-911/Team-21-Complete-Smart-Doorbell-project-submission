"""
hub/reply.py -- the short reply for the owner.

Team 21 design (template first):
  * One clear template per action: visitor, ring, message, cancel, urgent, dnd (on/off), held.
  * The battery sentence uses ONLY days_left as returned by the Assignment 1 model (hub/app.py
    battery_days). If the A1 model gave nothing, the reply says the estimate is unavailable; it never
    guesses a number.
  * The reply only states what the board decided and what the hub knows: the action, the gesture/word
    that caused it, today's visitor count, do-not-disturb state and days_left. It never says WHO the
    visitor is, and never reassures ("all is safe", "nothing to worry about").
  * While do not disturb is on, ring and message replies say the notification was HELD.
    Urgent is always delivered, and says so when do not disturb is on.

Optional language model (off by default): HUB_LM=qwen2.5:0.5b with Ollama running. Its sentence is
only used if it passes guard_lm_text() (no numbers, no identity claims, no reassurance, short), and the
battery sentence is always appended from the template, never from the model. HUB_LM=none (default)
always uses the template. A template reply earns the same marks as a language model.
"""
import os
import re
import time

import requests

LM = os.environ.get("HUB_LM", "none")
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434")

TIMEOUT_S = float(os.environ.get("HUB_LM_TIMEOUT", "5"))   # past this, the template answers instead
BACKOFF_S = 60          # after the language model fails or times out, use the template for this long,
_lm_down_until = 0.0    # so one slow model cannot make every later reply wait

LOW_BATTERY_DAYS = 14   # below this many days (from A1), add a charge reminder

CAUSE_TEXT = {          # what the board heard or saw, in plain words (from the 'cause' field)
    "gesture:wave": "a wave", "gesture:knock": "a knock", "gesture:circle": "a circle gesture",
    "gesture:shake": "a shake gesture", "gesture:tilt": "the device being tilted",
    "word:go": 'the word "go"', "word:on": 'the word "on"', "word:off": 'the word "off"',
    "word:stop": 'the word "stop"',
}

TEMPLATES = {
    "visitor": "Visitor detected at the door ({cause}).",
    "ring":    "A visitor asked you to come to the door ({cause}).",
    "message": "A visitor wants to leave a message ({cause}).",
    "cancel":  "The visitor cancelled their request ({cause}).",
    "urgent":  "URGENT: a visitor signalled an urgent request at the door ({cause}).",
    "dnd_on":  "Do not disturb is now ON: ring and message notifications will be held; urgent still comes through.",
    "dnd_off": "Do not disturb is now OFF: notifications are delivered again.",
}
HELD = {
    "ring":    "Notification held (do not disturb is on): a visitor asked you to come to the door ({cause}).",
    "message": "Notification held (do not disturb is on): a visitor wants to leave a message ({cause}).",
}
URGENT_DND_SUFFIX = " Delivered even though do not disturb is on."

BANNED = re.compile(r"\b(safe|secure|nothing to worry|no need to worry|don'?t worry|relax|everything is fine|"
                    r"all is well|friend|family|neighbou?r|delivery|courier|postman|stranger|intruder|"
                    r"burglar|police|he|she|his|her|named?)\b", re.I)

PROMPT = ("You are a smart doorbell writing ONE short sentence (at most 15 words) to the owner about this "
          "event: {action}, detected from {cause}. Do not mention numbers, the battery, or who the visitor "
          "might be. Do not reassure. Only restate the event.")


def battery_sentence(days_left, visitors):
    """Battery text built ONLY from the A1 model's days_left (None = the model did not answer)."""
    if days_left is None:
        s = "Battery estimate unavailable (battery model not reachable)."
    else:
        v_word = "visitor" if visitors == 1 else "visitors"
        s = f"Battery: about {days_left:.0f} days left (A1 model, {visitors} {v_word} today)."
        if days_left < LOW_BATTERY_DAYS:
            s += " Please charge it soon."
    return s


def template_text(action, cause, key=None, dnd=False):
    """The event sentence, without the battery part."""
    c = CAUSE_TEXT.get(cause, cause or "the doorbell")
    if key == "held":
        return HELD.get(action, "Notification held (do not disturb is on): {cause}.").format(cause=c)
    k = key if key in ("dnd_on", "dnd_off") else action
    text = TEMPLATES.get(k, "Doorbell event: {action} ({cause}).").format(cause=c, action=action)
    if action == "urgent" and dnd:
        text += URGENT_DND_SUFFIX
    return text


def guard_lm_text(text):
    """Accept a language-model sentence only if it cannot add facts: no digits, no identity, no reassurance."""
    t = (text or "").strip().split("\n")[0].strip()
    if not t or len(t.split()) > 20 or re.search(r"\d", t) or BANNED.search(t):
        return None
    return t


def make_reply(action, cause, days_left, visitors, key=None, dnd=False):
    """Returns (reply, source, milliseconds). `key` is 'held', 'dnd_on' or 'dnd_off' when relevant."""
    t0 = time.perf_counter()
    global _lm_down_until
    event = None
    source = "template"
    if LM.lower() != "none" and key not in ("dnd_on", "dnd_off", "held") and action != "urgent" \
            and time.monotonic() >= _lm_down_until:
        try:
            r = requests.post(f"{OLLAMA}/api/generate", timeout=TIMEOUT_S, json=dict(
                model=LM, prompt=PROMPT.format(action=action, cause=CAUSE_TEXT.get(cause, cause)),
                stream=False, options=dict(num_predict=30, temperature=0.2)))
            r.raise_for_status()
            event = guard_lm_text(r.json().get("response", ""))
            if event:
                source = f"language model {LM} (guarded)"
        except Exception:
            _lm_down_until = time.monotonic() + BACKOFF_S
    if not event:
        event = template_text(action, cause, key, dnd)
    text = f"{event} {battery_sentence(days_left, visitors)}"
    return text, source, round((time.perf_counter() - t0) * 1000, 1)
