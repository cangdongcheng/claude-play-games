"""Build a whole drawing in one go:  house.py PLAN.txt X0 [check]

PLAN.txt is a picture of the room, one letter per tile; its bottom line is the ground row I stand on. First lines "key # 0" say
which hotbar key holds what. Letters:  # stone   . background wall   - platform   D door (its lowest tile)   B bed (left end)
T torch   space or x: leave it. X0 is the screen x (1456 wide) of the middle of the FIRST column. Stand still, at most five
tiles from both ends. The button stays down and sweeps (0.2 s a tile; build.py needs 0.6 s), twice, so a missed tile is caught.
"check" only moves the mouse over the four corners. Why: seven messages of looking and clicking for one room, 17 Dec.
"""
import sys, time
import gamepad, copilot as c, little_hands as l, probe_hunter as p, shot_small, terra_io as t

TILE = 12.14; GROUND = 433.6                              # the middle of the tile row under my feet when I stand
lines = open(sys.argv[1]).read().splitlines(); x0 = float(sys.argv[2])
keys = {q.split()[1]: int(q.split()[2]) for q in lines if q.startswith("key ")}
rows = [q for q in lines if not q.startswith("key ")][::-1]                                  # row 0 = the ground
spot = {}
for r, line in enumerate(rows):
    for col, ch in enumerate(line):
        spot.setdefault(ch, []).append((col, r))
where = lambda q: (x0 + TILE * q[0], GROUND - TILE * q[1])

if __name__ == "__main__":
    l.busy(); gamepad.front(); time.sleep(.3)
    if c.View(gamepad.hwnd()).inventory_open():
        raise SystemExit("the bag is open")
    hand = p.Controls(gamepad.hwnd(), False); began = time.time(); wide = max(map(len, rows))

    def go(q, wait):
        if hand.user_moved() or not t.is_foreground(gamepad.hwnd()):
            raise SystemExit("stopped: somebody moved the mouse, or the game is not in front")
        hand.aim(*where(q)); time.sleep(wait)

    try:
        if "check" in sys.argv:
            for q in ((0, 0), (0, len(rows) - 1), (wide - 1, len(rows) - 1), (wide - 1, 0)):
                go(q, .6)
            raise SystemExit
        for ch in "#-.":                                  # blocks from the ground up, then the roof from the left; walls last
            if ch in spot and ch in keys:
                l.slot(keys[ch]); time.sleep(.15)
                for turn in range(2):
                    go(spot[ch][0], .1); hand.press()
                    for q in spot[ch] + [q for x in "DBT" if ch == "." for q in spot.get(x, [])]:
                        go(q, .2 if turn == 0 else .11)
                    hand.release(); time.sleep(.1)
        for ch in "TDB":
            if ch in spot and ch in keys:
                l.slot(keys[ch]); time.sleep(.2)
                for q in spot[ch]:
                    go(q, .15); hand.press(); time.sleep(.15); hand.release(); time.sleep(.3)
    finally:
        hand.release(); time.sleep(.2); shot_small.save(); print(f"{time.time() - began:.0f} s")
