"""Wait until the player says something new, then print it. Usage: wait_heard.py LINES_SEEN SECONDS"""
import os, sys, time
import chat
seen, end = int(sys.argv[1]), time.time() + float(sys.argv[2])
lines = []
while time.time() < end:
    if os.path.exists(chat.HEARD):
        lines = open(chat.HEARD, encoding="utf-8").read().splitlines()
        if len(lines) > seen:
            break
    time.sleep(0.2)
print("\n".join(lines[seen:]) or "(nothing heard)", f"\n[{len(lines)} lines so far]")
