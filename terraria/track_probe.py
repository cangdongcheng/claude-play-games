"""Fly under a Martian Probe's green light and stay there. Never clicks."""
import sys, time
import numpy as np, win32api, win32con
import terra_io as t
import probe_hunter as p

h = t.find_terraria()
held = {}

def setkey(ch, on):
    if held.get(ch, False) == on: return
    if on and not t.is_foreground(h): return
    vk = ord(ch)
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if on else win32con.KEYEVENTF_KEYUP, 0)
    held[ch] = on

def cone():
    """Green light: (centre x, top y, area) in reference px, or None."""
    a = t.grab(h, (0, 95, 1456, 800))[::4, ::4].astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    m = (g > 55) & (g > 1.7 * r) & (g > 1.45 * b)
    if m.sum() < 120: return None
    ys, xs = np.where(m)
    sx, sy = 1456 / a.shape[1], 705 / a.shape[0]
    mx = np.median(xs); keep = abs(xs - mx) < 130 / sx
    return np.median(xs[keep]) * sx, 95 + np.percentile(ys[keep], 2) * sy, int(keep.sum())

def run(seconds):
    t0 = time.time(); seen = 0; lost = None; n = 0
    last_lit = t0
    side = sys.argv[2] if len(sys.argv) > 2 else "D"
    try:
        while time.time() - t0 < seconds:
            n += 1
            if win32api.GetAsyncKeyState(p.VK_F8) & 0x8000: return "F8"
            if not t.is_foreground(h):
                for k in "WASD": setkey(k, False)
                return "lost focus"
            rare = p.text_state(t.grab(h, t.LINES["rare"]))
            if rare == "lit": last_lit = time.time()
            c = cone()
            if n % 8 == 0: p.log("rare", rare, "cone", c and tuple(round(v) for v in c), [k for k in held if held[k]])
            if not c:
                # Off screen: search toward the side it was last seen on.
                go = side if (seen <= 5 or time.time() - (lost or time.time()) > 0.4) else None
                for k in "WASD": setkey(k, k == go)
                if lost is None: lost = time.time()
                if seen > 5 and time.time() - lost > 5 and rare == "dim": return "green light gone (analyzer %s)" % rare
                if time.time() - last_lit > 12: return "no probe nearby"
                continue
            seen += 1; lost = None
            side = "D" if c[0] > 727 else "A"
            dx, dy = c[0] - 727, c[1] - 310   # cone top ~90 px above the player
            setkey("D", dx > 35); setkey("A", dx < -35)
            setkey("S", dy > 40); setkey("W", dy < -40)
        return "time limit"
    finally:
        for k in "WASD": setkey(k, False)

r = run(float(sys.argv[1]) if len(sys.argv) > 1 else 40)
p.log("TRACK STOP:", r)
for i in range(4):
    p.snapshot(h, f"track_{i}.png"); time.sleep(0.8)
