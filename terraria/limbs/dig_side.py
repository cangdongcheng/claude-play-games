"""dig_side.py a|d TILES [HOLD]   dig a 3-high tunnel sideways and walk into it (18 Dec: to reach a sparkle in the rock).
Each step: mine the three tiles in front (feet, middle, head), then walk one tile. Stops on water (bubbles) or below 40 % life,
freezing the game. Sword swings when life drops. Player at the screen centre (728, 408), feet 427, a tile about 12 points."""
import os, sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, little_hands as h, windows as w, probe_hunter as p
from dig_down import pick, hold, fight, FULL, UP

def main(way, tiles, sec):
    d = 1 if way == "d" else -1; key = ord(way.upper()); w.bring_to_front(gamepad.hwnd()); time.sleep(.15); pick(2); last = h.red()
    for n in range(tiles):
        r = h.red()
        if h.air() is not None: print(n, "water: stopped", flush=True); return
        if r < .4 * FULL:
            os.system(f'"{sys.executable}" -X utf8 {os.path.join(UP, "freeze.py")}'); print(n, "low life, frozen", r); return
        if r < last - 8: print(n, "hit: fighting", r); fight()
        last = r
        for y in (421, 409, 397):
            hold(728 + d * 16, y, sec)
        win32api.keybd_event(key, 0, 0, 0); time.sleep(.22); win32api.keybd_event(key, 0, 2, 0); time.sleep(.1)
        print(n, "life", round(100 * h.red() / FULL), "%", flush=True)

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 1.6)
