"""Live test in hover mode (never attacks): freeze, unfreeze, F9, mouse nudge, F8."""
import os, subprocess, sys, time
import numpy as np, win32api, win32con
import terra_io as t, copilot as c

h = t.find_terraria()
HERE = os.path.dirname(os.path.abspath(__file__))
P = subprocess.Popen([sys.executable, os.path.join(HERE, "copilot.py"), "--no-mic", "--mute", "--minutes", "1.5"])


def send(s):
    with open(c.CMD_FILE, "a", encoding="utf-8") as f:
        f.write(s + "\n")


def key(vk):
    win32api.keybd_event(vk, 0, 0, 0); time.sleep(.06); win32api.keybd_event(vk, 0, 2, 0)


def change():
    """How much the picture around the player changes in 1.5 s. Near zero means frozen."""
    a = t.grab(h, (500, 250, 960, 700)).astype(int)
    time.sleep(1.5)
    return float(np.abs(t.grab(h, (500, 250, 960, 700)).astype(int) - a).mean())


def check(name, ok, extra=""):
    print("PASS" if ok else "FAIL", name, extra, flush=True)


def frozen(name):
    d = change()
    check(name, d < .05 and not t.is_foreground(h), f"(change {d:.3f})")


def running(name):
    d = change()
    check(name, d > .05 and t.is_foreground(h), f"(change {d:.3f})")


try:
    time.sleep(2.5); send("pause"); time.sleep(1); frozen("pause freezes the game")
    send("hover 60"); time.sleep(1); running("hover unfreezes it")
    a = c.View(h).minimap(); key(0x78); time.sleep(2)
    check("F9 climbs", np.abs(c.View(h).minimap() - a).mean() > .5, f"(map change {np.abs(c.View(h).minimap() - a).mean():.2f})")
    send("pause"); time.sleep(1); frozen("pause freezes while playing")
    send("resume"); time.sleep(1); running("resume works")
    t1 = time.time(); win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 150, 90, 0, 0)
    while t.is_foreground(h) and time.time() - t1 < 3: time.sleep(.005)
    t1 = time.time() - t1; time.sleep(.3)      # let the last frame be drawn
    frozen(f"mouse nudge freezes it in {t1:.2f}s")
    send("resume"); time.sleep(1); running("resume works after a nudge")
    key(0x77); time.sleep(1); frozen("F8 freezes it"); check("F8 ends the helper", P.poll() is not None)
finally:
    if P.poll() is None: send("stop"); time.sleep(2)
    if P.poll() is None: P.terminate()
