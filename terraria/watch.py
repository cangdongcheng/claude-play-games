"""Watch a running fight: return early on a new wish, a freeze, or low health. Usage: watch.py SECONDS"""
import os, sys, time
import terra_io as t, copilot as c

h = t.find_terraria()
W = os.path.join(c.HERE, "wishes.txt")
size, low, end = os.path.getsize(W), 20, time.time() + float(sys.argv[1])
why = "time"
while time.time() < end:
    if os.path.getsize(W) > size: why = "new wish"; break
    if not t.is_foreground(h): why = "frozen"; break
    low = min(low, c.View(h).hearts())
    if low < 9: why = "low health"; break
    time.sleep(.2)
print("watch:", why, "| lowest hearts", low, "| now", c.View(h).hearts())
print(open(W, encoding="utf-8").read()[-300:] if why == "new wish" else "", end="")
