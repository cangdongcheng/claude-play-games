"""shaft.py ROWS [BUDGET]: dig straight down ROWS rows, 2 wide (I am wider than one tile).

Smart cursor on; point FAR down-left, then FAR down-right, and hold the pickaxe: the game takes the next block on each line, so the two
tiles under me go in turn without aiming at tiles (the player: "you really have to learn autocursor, because it allow you to fuzzy
control and allow higher level abstraction"). Without smart cursor (state unknown or the flip did not help) it aims at the two tiles
under the feet instead, one aim and a long hold each (that dug when aiming every frame did not, 19 Dec).
Outcome: I go down (the land slides up) or blocks come onto the bar. Budget 1.5 s a row in dirt, 2.5 s in stone, + 3 s; no outcome
for 4 s = check once (pickaxe lit, smart cursor), then stop with exit 3. A hit stops it at once. Logged in skills.log."""
import sys, time
a = sys.argv[1:]; sys.argv = ["x"]
import day, gamepad, windows as w, player as pl, skill as k
from day import ME, TILE
ROWS = float(a[0]) if a else 8; PER = 2.0


def main():
    w.bring_to_front(gamepad.hwnd()); time.sleep(.1); h = day.Hands(); s = pl.Screen(); f = pl.Feel()
    if not k.hold(h, day.PICK, s): print("shaft: the pickaxe will not light"); return 3
    sm = k.smart(h, s, True, 0, 1)
    if sm is None: sm = True                                            # cannot tell in this light: try far aim; the outcome check flips it if wrong
    s.look(); f.look(s); loot = k.Loot(s); L0 = k.hearts(s) or 0
    budget = float(a[1]) if len(a) > 1 else ROWS * PER + 3
    b = k.Budget("dig shaft", budget, 4, "depth or blocks"); y0 = best = f.y; blocks = 0; checked = 0; t0 = time.time()
    while True:
        s.look(); f.look(s); now = time.time()
        if not k.front(): h.free(); b.end("game not in front", False); return 3
        ok, L = k.life_ok(s, L0); L0 = max(L0, L) if ok else L0
        if not ok: h.free(); b.end(f"hit: heart pixels {L0} -> {L}", False, rows=round((best - y0) / TILE, 1)); return 3
        if f.y > best + .4 * TILE: best = f.y; b.progress()
        if loot.changed(s): blocks += 1; b.progress()
        rows = (best - y0) / TILE                                       # depth from motion only: smart cursor also mines the side walls, so blocks/2 said 10 rows for 7 (19 Dec)
        if rows >= ROWS: h.free(); b.end(f"down {rows:.1f} rows", True, smart=sm, blocks=blocks); return 0
        late = b.late()
        if late and checked < 2:
            # deduce: pointing FAR mines only with smart cursor on (a far pointer is out of reach otherwise), so far aim + nothing
            # mined + the pickaxe lit = smart cursor is off: flip it. If that does not help either, aim at the tiles myself.
            checked += 1; h.use(False); s.look(); lit = day.lit_slot(s)
            if lit != day.PICK: k.hold(h, day.PICK, s); fix = "pickaxe was not lit"; checked -= 1
            elif sm is not False and checked == 1: day.key(day.CTRL, True); time.sleep(.1); day.key(day.CTRL, False); sm = True; fix = "far aim mined nothing: smart cursor must be off, flipped it"
            else: sm = False; fix = "still nothing: aiming at the tiles myself"
            day.say("shaft late, checked: " + fix); b.seconds = b.used() + 6; b.progress(); continue
        if late:
            from PIL import Image
            import os
            pic = os.path.join(day.SHOTS, time.strftime("%H%M%S") + "_shaft_late.png"); Image.fromarray(s.crop(0, (0, 0, 1456, 819)).copy()).save(pic)
            h.free(); w.park(); b.end(f"{late} even after the check; frozen, picture {pic}", False, rows=round(rows, 1)); return 3
        side = -1 if int((now - t0) / .8) % 2 else 1
        if sm:
            k.far(h, .3 * side, 1); h.use(True)
        else:                                                            # one aim, a long hold
            h.use(False); h.c.aim(ME[0] + 6 * side, ME[1] + 2.3 * TILE); time.sleep(.06); h.use(True); time.sleep(.7)


if __name__ == "__main__":
    code = main(); h = day.Hands(); h.free(); s = pl.Screen(); k.hold(h, day.SWORD, s); sys.exit(code)
