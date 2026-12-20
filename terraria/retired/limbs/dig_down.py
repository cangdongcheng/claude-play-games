"""dig_down.py TILES   dig a 2-wide shaft straight down under the player, with a reflex.
Before every tile: if life fell since the last look, swing the sword (slot 1) left and right before digging on.
Below 30% of full life it freezes the game and ends. The player is at the screen centre (728, 408 in frame points),
feet at about 427; a tile is about 12 frame points. Each tile is held until it breaks (damage resets on another tile)."""
import os, sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import numpy as np, terra_io as t
import gamepad, little_hands as h, windows as w, probe_hunter as p

UP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = int(open(os.path.join(UP, "full.txt")).read())
CX, FEET = 728, 427
HOLD = float(os.environ.get("DIGHOLD", "1.0"))   # stone needs about 1.8 s with the copper pickaxe
c = p.Controls(gamepad.hwnd(), False)

def pick(slot):
    for _ in range(14):
        s = h.lit()
        if s == slot: return True
        win32api.mouse_event(0x0800, 0, 0, -120 if (slot - (s or 1)) % 10 <= 5 else 120); time.sleep(.22)
    return h.lit() == slot

def hold(x, y, sec):
    c.aim(x, y); time.sleep(.05)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(sec); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)

def fight():
    pick(1)
    for _ in range(3):
        hold(CX - 40, 408, .4); hold(CX + 40, 408, .4); hold(CX, 370, .4)   # sides and above (death 49: zombies dropped into the shaft)
    pick(2)

def seal(slot):
    """Roof over the head with blocks from SLOT, so nothing follows me down (18 Dec, deaths 48-50 at night)."""
    if not pick(slot): print("no block slot", slot); return pick(2)
    for y in (378, 366):
        for x in (CX - 6, CX + 6): hold(x, y, .25)
    pick(2); print("sealed above", flush=True)

TORCH = int(os.environ.get("TORCH", "9"))            # torch slot; 0 = none

def look():
    """The ground round my feet; it scrolls up as I go down, so it changes every row I really dig."""
    return t.grab(gamepad.hwnd(), (CX - 60, FEET - 30, CX + 60, FEET + 60)).astype(float)

def main(tiles, roof=5, at=3):
    w.bring_to_front(gamepad.hwnd()); time.sleep(.15); pick(2); last = h.red(); before = look(); same = 0
    for n in range(tiles):
        if n:                                            # deaths 59, 61: it printed "life 100 %" row after row while nothing broke
            now = look(); same = same + 1 if np.abs(now - before).mean() < 4 else 0; before = now
            if same >= 2:
                print(n, "NOT DIGGING: the ground under me did not change for 2 rows", flush=True); return False
        for x in (CX - 6, CX + 6):
            if h.air() is not None:                      # death 54: dug into a flooded pocket and drowned. Swim up and stop.
                win32api.keybd_event(0x20, 0, 0, 0); time.sleep(3.5); win32api.keybd_event(0x20, 0, 2, 0)
                print(n, "water: swam up, stopped", flush=True); return
            r = h.red()
            if r < .3 * FULL:
                os.system(f'"{sys.executable}" -X utf8 {os.path.join(UP, "freeze.py")}'); print(n, "low life, frozen", r); return
            if r < last:
                print(n, "hit: fighting", r); fight()
            last = r
            if not gamepad.dig_toward(0, 1, seconds=HOLD, budget=max(2.5, HOLD + .5)):   # FAR below with smart cursor (gamepad.dig_toward;
                print(n, "NOT DIGGING (gamepad.dig_toward)", flush=True); return False      # the user: never point near the body)
        print(n, "life", round(100 * h.red() / FULL), "%", flush=True)
        if n == at and roof: time.sleep(.4); seal(roof)
        if n % 6 == 5 and TORCH:                         # the player: "digging down without torch" shows the stream a black screen
            pick(TORCH); time.sleep(.15); hold(CX - 12, FEET - 17, .2); pick(2)

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10, int(sys.argv[2]) if len(sys.argv) > 2 else 5)
