"""Walk across the land, hop over what blocks the way, swing the sword: roam.py A|D [seconds] [quiet]

Stuck? It steps back, jumps and puts dirt under its feet (slot 9), like a person would, and tries again.
Comes back early when health is low, when two hearts were lost at once, or when the way stays blocked.
Writes roam.png: one picture per 6 s of walk, so that nothing we passed is missed. "quiet" keeps the sword down.
"""
import sys, time
import numpy as np
from PIL import Image
import win32api, win32con
import gamepad, probe_hunter as p, shot_small, terra_io as t
from little_hands import busy, red, slot

UP = win32con.KEYEVENTF_KEYUP
way = sys.argv[1]; limit = float(sys.argv[2]) if len(sys.argv) > 2 else 24
quiet = "quiet" in sys.argv
hand = p.Controls(gamepad.hwnd(), False); held = set(); views = []; why = "time is up"


def key(k, down):
    if (k in held) != down:
        vk = 0x20 if k == "_" else ord(k)
        win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if down else UP, 0)
        (held.add if down else held.discard)(k)


def ground():
    """The land around us, flattened to edges so that light and sky do not matter."""
    g = t.grab(gamepad.hwnd(), (472, 300, 984, 620)).astype(float).mean(2)
    r = g.shape[1] / 512   # we ourselves and the mouse arrow never slide: leave them out
    g[int(60 * r):int(142 * r), int(170 * r):int(345 * r)] = g[int(150 * r):].mean()
    g = g[:g.shape[0] // 4 * 4, :g.shape[1] // 4 * 4].reshape(g.shape[0] // 4, 4, -1, 4).mean((1, 3))
    return g - g.mean()


def moved(old, new):
    """How far the land slid sideways between two looks, in reference pixels (phase correlation)."""
    f = np.fft.fft2(old) * np.conj(np.fft.fft2(new)); f /= np.abs(f) + 1e-9
    c = np.fft.ifft2(f).real; x = int(c.argmax()) % c.shape[1]
    x = x - c.shape[1] if x > c.shape[1] // 2 else x
    return x * 512 / c.shape[1]


def climb(tries):
    """Pillar up: short jumps with dirt placed under the feet, a little away from the wall."""
    hand.release(); key("_", False); key(way, False); time.sleep(.2)
    back = "A" if way == "D" else "D"
    key(back, True); time.sleep(.12 + .08 * tries); key(back, False); time.sleep(.3)
    slot(9); hand.aim(728, 437); hand.press()
    for _ in range(5):
        key("_", True); time.sleep(.22); key("_", False); time.sleep(.42)
    hand.release(); time.sleep(.2); slot(1)
    hand.aim(728 + (45 if way == "D" else -45), 405)
    key("_", True); time.sleep(.12); key(way, True); time.sleep(.55); key("_", False)
    if not quiet:
        hand.press()


busy(); gamepad.front(); time.sleep(.15); slot(1)
begin = red(); now = time.time(); end = now + limit; hop = shot = beat = 0; stuck = 0; path = []; climbs = 0; drink = 0
hand.aim(728 + (45 if way == "D" else -45), 405)
last = ground(); health = begin
try:
    key(way, True)
    if not quiet:
        hand.press()
    while time.time() < end:
        now = time.time()
        if not t.is_foreground(gamepad.hwnd()):
            why = "another window came in front"; break
        if hand.user_moved():
            why = "the player moved the mouse"; break
        if now > shot:
            views.append(t.grab(gamepad.hwnd(), (228, 150, 1228, 680))); shot = now + 6
        if now > beat:
            beat = now + .35; new = ground(); path.append(moved(last, new)); last = new
            if abs(path[-1]) < 12:
                key("_", False); time.sleep(.04); key("_", True); hop = now + .7
            if len(path) > 8 and abs(sum(path[-9:])) < 70:
                climbs += 1
                if climbs > 4:
                    why = "the way is blocked"; break
                climb(climbs); path = []; last = ground(); end += 5
            elif len(path) > 20:
                climbs = 0
            r = red()
            if r < 320 and now > drink:
                key("H", True); time.sleep(.12); key("H", False); drink = now + 61; time.sleep(.2)
                why = f"drank a potion at {r} of 680"; break
            if r < 200:
                why = f"health is low: {r} of 680"; break
            if r < health - 270:
                why = f"that hurt: {r} of 680"; break
            health = max(r, health - 8)
        if now > hop:
            key("_", False)
        time.sleep(.03)
finally:
    for k in list(held):
        key(k, False)
    hand.release(); time.sleep(.1)
    views.append(t.grab(gamepad.hwnd(), (228, 150, 1228, 680)))
    print(why, "| hearts", red(), "| pictures", len(views), "| last steps", [round(v) for v in path[-12:]]); shot_small.save()
    cells = [Image.fromarray(np.asarray(v)[:, :, :3].astype("uint8")).resize((620, 329)) for v in views]
    sheet = Image.new("RGB", (1250, 335 * ((len(cells) + 1) // 2)))
    for n, c in enumerate(cells):
        sheet.paste(c, (630 * (n % 2), 335 * (n // 2)))
    sheet.save("roam.png")
