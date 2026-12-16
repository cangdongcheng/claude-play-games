"""The small voice:  voice.py MINUTES     says every new line of status.txt aloud, the newest first when they pile up (no thinking needed)"""
import sys, time
import chat, talk

end, seen = time.time() + float(sys.argv[1]) * 60, len(talk.lines(talk.FEEDS["GAME"]))
while time.time() < end:
    time.sleep(.3); now = talk.lines(talk.FEEDS["GAME"])
    if len(now) <= seen:
        continue
    seen = len(now); text = now[-1].split("|", 1)[-1].strip()
    if text:
        with open(chat.SAY, "a", encoding="utf-8") as f:
            f.write(" ".join(text.split()) + "\n")
        print(time.strftime("%H:%M:%S"), text, flush=True)
