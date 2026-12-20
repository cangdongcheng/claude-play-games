"""box.py [SLOT]   wall the player in with blocks in about 2 s: two walls 3 high and a roof (dirt, slot 6 by default).
Made after deaths 49, 50, 58-60: respawning at night on the graveyard spawn, zombies kill a 100-life player in seconds.
The mouse is held down and swept over the tiles: a held button places one block per use, wherever the cursor is.
Then dig down inside the box (dig_down.py N 0): the box is the roof."""
import sys, time, win32api, win32con
from dig_down import c, pick, CX, FEET

SPOTS = [(CX - 18, FEET + 6), (CX + 18, FEET + 6),             # low corners, for ground lower on one side (death 50)
         (CX - 18, FEET - 6), (CX + 18, FEET - 6),
         (CX - 18, FEET - 18), (CX + 18, FEET - 18),
         (CX - 18, FEET - 30), (CX + 18, FEET - 30),
         (CX - 18, FEET - 42), (CX - 6, FEET - 42), (CX + 6, FEET - 42), (CX + 18, FEET - 42)]

def box(slot=6):
    pick(slot); time.sleep(.1)
    for _ in range(2):                                          # twice: a placement missed while the arm was busy
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
        for x, y in SPOTS:
            c.aim(x, y); time.sleep(.13)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)

if __name__ == "__main__":
    box(int(sys.argv[1]) if len(sys.argv) > 1 else 6)
