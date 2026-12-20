"""chop.py a|d TREES   fell the next TREES trees on one side: find trunks by their bark, walk to the nearest, chop at its foot with the axe.
Daylight forest only. Stops when life drops below 60 % (then the sword is in hand). Prints the trees felled."""
import os, sys, time, win32api, win32con
import numpy as np
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, little_hands as h, windows as w, probe_hunter as p, terra_io as t

UP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FULL = int(open(os.path.join(UP, "full.txt")).read())
c = p.Controls(gamepad.hwnd(), False); K = 1456 / 1920                        # real pixels -> frame points
PX, PY = 960, 540                                                     # the player, real pixels (the camera is on me)


def key(k, down): win32api.keybd_event(k, 0, 0 if down else 2, 0)


def pick(slot):
    for _ in range(14):
        s = h.lit()
        if s == slot: return True
        win32api.mouse_event(0x0800, 0, 0, -120 if (slot - s) % 10 <= 5 else 120); time.sleep(.22)
    return h.lit() == slot


def trunks():
    """Trunk columns (real x) and the foot of each: bark brown in most rows between canopy and ground."""
    g = np.asarray(t.grab(gamepad.hwnd(), (0, 0, 1456, 819))).astype(int); band = g[300:680]
    bark = (band[..., 0] > 110) & (band[..., 0] < 185) & (band[..., 1] > 75) & (band[..., 1] < 130) & (band[..., 2] > 45) & (band[..., 2] < 100) & (band[..., 0] - band[..., 2] > 45)
    col = bark.mean(0) > .35; out = []; x = 0
    while x < len(col):
        if col[x]:
            e = x
            while e + 1 < len(col) and col[e + 1]: e += 1
            m = (x + e) // 2
            if 4 <= e - x <= 30 and abs(m - PX) > 25:
                r = int(np.median(np.nonzero(bark[:, m])[0]))              # down the trunk from its middle to the grass (dirt is bark-brown too)
                while r + 1 < len(bark) and bark[r + 1, max(0, m - 2):m + 3].any(): r += 1
                out.append((m, 300 + r))
            x = e + 1
        else:
            x += 1
    return out


def main(side, n):
    w.bring_to_front(gamepad.hwnd()); time.sleep(.15); felled = 0; sign = -1 if side == "a" else 1; k = ord(side.upper())
    def run(sec):                                                     # slimes are slow and not worth killing (the player): run on, hopping
        key(k, True)
        for _ in range(int(sec / .45)):
            key(0x20, True); time.sleep(.15); key(0x20, False); time.sleep(.3)
        key(k, False)
    last = h.red()
    for _ in range(n * 4):
        r = h.red()
        if r < .35 * FULL:
            print("low life: running on", r, flush=True); run(4); last = h.red(); continue
        ahead = [q for q in trunks() if (q[0] - PX) * sign > 0]
        if not ahead:
            key(k, True); time.sleep(.6); key(k, False); continue
        x, foot = min(ahead, key=lambda q: abs(q[0] - PX))
        if abs(x - PX) > 70:
            key(k, True); time.sleep(min(.9, (abs(x - PX) - 55) / 400)); key(k, False); time.sleep(.15); continue
        pick(3); c.aim(x * K, (foot - 12) * K); time.sleep(.05); last = h.red(); hit = False
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
        for _ in range(11):
            time.sleep(.5); r = h.red()
            if r < last - 5: hit = True; break
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
        if hit:
            print("hit while chopping: running on", flush=True); run(2.5); continue
        felled += 1; print("felled", felled, flush=True)
        key(k, True); time.sleep(.35); key(k, False)                   # step on the wood
        if felled >= n: break
    print("done:", felled, "trees")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
