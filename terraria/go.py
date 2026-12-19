"""The legs:  go.py A|D TILES [bridge]     walk that many tiles as one smooth move

I (the slow brain, 10 s per thought) only say where to; this skill looks five times a second and does the rest:
it measures its own steps from how the land slides by, hops over what blocks the way, brakes in time, and stops
and turns back when the air gets short, stops when we fall, when we are wounded or when a wall stays. Its radar takes our own movement out of the picture: what
still moves and comes nearer within a second is a monster. Then it stands and shoots first (turret.py), and walks on. "bridge" puts stones (slot 10) under the next step.
Prints how far we got, as tiles to the side and tiles down. The quick reflexes (guard.py) stay on duty behind it.
"""
import os, subprocess, sys, time
import numpy as np
import win32api, win32con
import gamepad, little_hands as l, probe_hunter as p, shot_small, terra_io as t

UP = win32con.KEYEVENTF_KEYUP; TILE = 12.14


def ground():
    """The land around us, flat and with soft borders; we ourselves (in the middle) are left out. And the raw picture."""
    global SCALE
    raw = t.grab(gamepad.hwnd(), (472, 280, 984, 600)).astype(np.int32).sum(2); r = raw.shape[1] / 512; SCALE = 2 / r
    g = raw[::2, ::2]; g = np.log(g[:g.shape[0] // 16 * 16, :g.shape[1] // 16 * 16] + 12.0)     # every second pixel, and a size the FFT likes
    q = r / 2                                            # at night the dark ground counts as much as a torch (log)
    g[int(95 * q):int(170 * q), int(225 * q):int(310 * q)] = g.mean()
    return (g - g.mean()) * WINDOW(g.shape), raw


_window = {}; SCALE = 2 * t.REF_W / 1920                # reference pixels per pixel of the small picture; ground() corrects it


def WINDOW(shape):
    if shape not in _window:
        _window[shape] = np.hanning(shape[0])[:, None] * np.hanning(shape[1])
    return _window[shape]


def radar(old, new, dx, dy):
    """The nearest thing that moves by itself: (right, down, distance, size) from us, or None."""
    k = new.shape[1] / 512; X, Y = round(dx * k), round(dy * k); h, w = new.shape; best = np.full((h, w), 999.0)
    for j in range(-2, 3):
        for i in range(-2, 3):
            best = np.minimum(best, np.abs(np.roll(old, (-Y + j, -X + i), (0, 1)) - new))
    m = max(abs(X), abs(Y)) + 3; move = best > 95; move[:m] = move[-m:] = False; move[:, :m] = move[:, -m:] = False
    c = int(12 * k); cells = move[:h // c * c, :w // c * c].reshape(h // c, c, -1, c).mean((1, 3)) * 144
    y, x = np.mgrid[:cells.shape[0], :cells.shape[1]]; x = x * 12 + 6 + 472 - 728; y = y * 12 + 6 + 280 - 405
    far = np.hypot(x, y); cells[(far < 52) | (y > 35)] = 0
    hit = cells > 35
    if not hit.any():
        return None
    i = np.argmin(np.where(hit, far, 999)); return x.flat[i], y.flat[i], far.flat[i], cells.flat[i]


def slide(old, new):
    """How far we moved between two looks: right, down (reference pixels)."""
    f = np.fft.rfft2(old) * np.conj(np.fft.rfft2(new)); f /= np.abs(f) + 1e-9
    c = np.fft.irfft2(f, old.shape); y, x = np.unravel_index(int(c.argmax()), c.shape); k = SCALE
    x = x - c.shape[1] if x > c.shape[1] // 2 else x; y = y - c.shape[0] if y > c.shape[0] // 2 else y
    return x * k, y * k


def key(vk, down):
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if down else UP, 0)


def tiptoe(way, tiles):
    """Short and exact: tap, let the legs come to rest, measure, tap again."""
    side = 1 if way == "D" else -1; hand = p.Controls(gamepad.hwnd(), False); l.busy(); gamepad.front(); time.sleep(.15)
    last = ground()[0]; x = y = 0; log = []
    while side * x < (tiles - .4) * TILE and len(log) < 14 and not hand.user_moved():
        left = tiles - side * x / TILE
        key(ord(way), True); time.sleep(min(.12 + .05 * left, .4)); key(ord(way), False); time.sleep(.3)
        new = ground()[0]; dx, dy = slide(last, new); last = new; x += dx; y += dy; log.append(round(dx))
        if len(log) > 2 and max(map(abs, log[-3:])) < 2:
            break
    return f"tiptoe {log}: {x / TILE:.1f} sideways, {y / TILE:.1f} down, hearts {l.red()}"


def go(way, tiles, bridge=False, fights=0):
    side = 1 if way == "D" else -1; vk = ord(way); hand = p.Controls(gamepad.hwnd(), False)
    l.busy(); gamepad.front(); time.sleep(.15)
    if bridge:
        l.slot(10); hand.aim(728 + 15 * side, 433); hand.press()
    start = l.red(); x = y = 0; last, raw = ground(); steps = []; hops = 0; near = None; log = []; why = "there"; end = time.time() + 4 + tiles * (1.1 if bridge else .5)
    try:
        key(vk, True)
        while side * x < tiles * TILE - (0 if bridge else 8 + .8 * abs(log[-1][0]) if log else 14):      # the faster, the earlier the brake
            if bridge:                                    # slower: a stone needs a quarter of a second
                key(vk, False); time.sleep(.1); key(vk, True); time.sleep(.14)
            else:
                time.sleep(.17)
            if not t.is_foreground(gamepad.hwnd()) or hand.user_moved():
                why = "the player took over"; break
            if l.red() < start - 70:
                why = "wounded"; break
            new, now = ground(); dx, dy = slide(last, new)
            foe = radar(raw, now, dx, dy) if abs(dx) < 70 and abs(dy) < 70 and not bridge else None
            last, raw = new, now
            if foe and near and foe[2] < 190 and foe[2] < near[2] - 3 and foe[2] / (near[2] - foe[2]) < 6:
                why = f"company at {foe[0]:.0f},{foe[1]:.0f}"; break
            near = foe
            if abs(dx) < 70 and abs(dy) < 110:
                x += dx; y += dy; steps.append((dx, dy)); log.append((round(dx), round(dy)))
            if sum(s[1] for s in steps[-5:]) > 8 * TILE:
                why = "falling"; break
            if len(steps) > 3 and abs(sum(s[0] for s in steps[-3:])) < 5:
                hops += 1; steps = []
                if hops > 4:
                    why = "a wall"; break
                key(0x20, True); time.sleep(.16 + .08 * hops); key(0x20, False); end += 1
            breath = l.air()
            if breath is not None and breath <= 6:        # back the way I came: there was air
                why = f"water, {breath} bubbles"; key(vk, False); back = ord("A" if way == "D" else "D"); key(back, True)
                late = time.time() + 9
                while l.air() is not None and time.time() < late:
                    key(0x20, True); time.sleep(.3); key(0x20, False); time.sleep(.12)
                time.sleep(.4); key(back, False); break
            if time.time() > end:
                why = "time is up"; break
    finally:
        key(vk, False); key(0x20, False); hand.release(); print("steps", log)
    if why.startswith("company"):
        print(why, f"after {side * x / TILE:.0f}", flush=True)
        subprocess.run([sys.executable, "turret.py", "4"], cwd=os.path.dirname(os.path.abspath(__file__)))
        left = tiles - side * x / TILE
        if left > 1 and fights < 6:
            return go(way, left, bridge, fights + 1)
    return f"{why}: {x / TILE:.0f} sideways, {y / TILE:.0f} down, hearts {l.red()}"


if __name__ == "__main__":
    far = float(sys.argv[2]); bridge = "bridge" in sys.argv
    print(tiptoe(sys.argv[1], far) if far < 7 and not bridge else go(sys.argv[1], far, bridge)); time.sleep(.25); shot_small.save()
