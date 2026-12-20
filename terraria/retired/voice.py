"""The small voice:  voice.py MINUTES     says every new line of status.txt aloud, the newest first when they pile up (no thinking needed)"""
import os, random, sys, time
import chat, talk

# Thinking takes me ten seconds and more. A person would nod at once, so the voice nods by itself when the player talks to me.
NODS = ["Mm-hm, one second!", "I hear you, let me look.", "Got it, give me a moment.", "Yes? Let me check.", "Okay, on it.", "Heard you! Thinking."]
heard, nodded = os.path.getsize(chat.HEARD), 0


def say(text):
    with open(chat.SAY, "a", encoding="utf-8") as f:
        f.write(" ".join(text.split()) + "\n")


def nod():
    """One short answer after the player's sentence, at most every 12 seconds, not after half words."""
    global heard, nodded
    size = os.path.getsize(chat.HEARD)
    if size <= heard:
        return
    with open(chat.HEARD, "rb") as f:
        f.seek(heard); new = f.read().decode("utf-8", "replace")
    heard = size; words = " ".join(x.split("|", 2)[-1] for x in new.splitlines()).lower()
    if time.time() - nodded > 12 and (any(w in words for w in ("claude", "cloud", "you", "?", "can ", "please"))) and len(words.split()) > 2:
        nodded = time.time(); say(random.choice(NODS))


end, seen = time.time() + float(sys.argv[1]) * 60, len(talk.lines(talk.FEEDS["GAME"]))
while time.time() < end:
    time.sleep(.2); nod(); now = talk.lines(talk.FEEDS["GAME"])
    if len(now) <= seen:
        continue
    seen = len(now); text = now[-1].split("|", 1)[-1].strip()
    if text:
        say(text); nodded = time.time()
        print(time.strftime("%H:%M:%S"), text, flush=True)
