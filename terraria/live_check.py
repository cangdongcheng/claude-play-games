"""Live test in hover mode (never attacks): hotkey, pause, resume, mouse nudge, freeze."""
import subprocess, sys, time
import numpy as np, win32api, win32con
import terra_io as t, copilot as c
h = t.find_terraria()
P = subprocess.Popen([sys.executable, "copilot.py", "--no-mic", "--mute", "--minutes", "1.5"])
def send(s): open(c.CMD_FILE, "a").write(s + "\n")
def key(vk): win32api.keybd_event(vk, 0, 0, 0); time.sleep(.06); win32api.keybd_event(vk, 0, 2, 0)
def inv(): return c.View(h).inventory_open()
def still(): 
    a = t.grab(h, (500, 250, 960, 700)).astype(int); time.sleep(1.5)
    return float(np.abs(t.grab(h, (500, 250, 960, 700)).astype(int) - a).mean())
def check(name, ok, extra=""): print("PASS" if ok else "FAIL", name, extra, flush=True)
try:
    time.sleep(2.5); check("starts frozen", inv() and still() < .05, still())
    send("hover 40"); time.sleep(1.5); check("hover unfreezes", not inv(), still())
    m = c.View(h).right.copy(); key(0x78); time.sleep(2.2)
    check("F9 climbs", np.abs(c.View(h).right - m).mean() > 1, np.abs(c.View(h).right - m).mean())
    send("pause"); time.sleep(1.2); check("pause freezes", inv() and still() < .05, still())
    send("resume"); time.sleep(1.5); check("resume works", not inv())
    t1 = time.time(); win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 150, 90, 0, 0)
    while not inv() and time.time() - t1 < 3: time.sleep(.01)
    check("mouse nudge freezes", inv() and still() < .05, f"{time.time()-t1-1.5:.2f}s or less")
    key(0x77); time.sleep(1.5); check("F8 stops helper", P.poll() is not None)
finally:
    if P.poll() is None: send("stop"); time.sleep(2)
    if P.poll() is None: P.terminate()
