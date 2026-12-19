"""Fly a search pattern without attacking until the rare creature line lights up, then hold still.

Holding still lets a Martian Probe spot the player and escape, which starts the invasion.
Usage: probe_search.py PATTERN SECONDS    PATTERN like "S3 A2 D4 W3" (key + seconds), repeated.
"""
import sys, time
import numpy as np
import win32api
from PIL import Image
import terra_io as t, copilot as c, probe_hunter as p, windows

h = t.find_terraria()
pattern = [(x[0], float(x[1:])) for x in sys.argv[1].split()]
end = time.time() + float(sys.argv[2])
hand = p.Controls(h, False)
rare = lambda: p.text_state(t.grab(h, t.LINES["rare"]))
key = lambda k, up=False: win32api.keybd_event(ord(k), 0, 2 if up else 0, 0)
windows.bring_to_front(h); time.sleep(.3)
hand.aim(728, 250); hand.key(p.SAFE_SLOT)
why, held, saw = "time limit", None, 0
try:
    while why == "time limit" and time.time() < end:
        for k, s in pattern:
            stop = time.time() + s
            key(k); held = k
            while time.time() < min(stop, end) and why == "time limit":
                if not t.is_foreground(h) or hand.user_moved():
                    why = "the player took over"
                elif c.View(h).hearts() < 12:
                    why = "health low"
                elif rare() == "lit":
                    saw += 1
                    if saw >= 3: why = "RARE"
                else:
                    saw = 0
                time.sleep(.02)
            key(k, True); held = None
            if why != "time limit" or time.time() > end: break
    print(time.strftime("%H:%M:%S"), why, flush=True)
    if why == "RARE":
        p.tell("Found something rare! Holding still so it can spot us.")
        start = time.time()
        while time.time() - start < 14 and t.is_foreground(h):
            i = int(time.time() - start)
            Image.fromarray(t.grab(h, (0, 0, 1456, 819))).resize((728, 410)).save(f"{c.HERE}/rare_{i:02d}.png")
            print(i, rare(), c.View(h).hearts(), flush=True)
            time.sleep(1)
finally:
    if held: key(held, True)
    if t.is_foreground(h): windows.park()
