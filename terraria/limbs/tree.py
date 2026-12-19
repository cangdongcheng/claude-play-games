"""tree.py X [CHOP_BUDGET]: fell the tree whose trunk stands at real-pixel X of the last picture.

1. Walk to it (budget: 1 s per 6 tiles + 2 s; progress = the land slides; jump when it does not).
2. Axe in hand, smart cursor on, point FAR toward the trunk and hold (the player: "press control to auto chop"; "point to a direction
   far"). Outcome = wood on the bar. Budget 5 s (the player, 19 Dec: "for not chopping down trees under like 5 seconds after you hold
   axe and long click, it could very well be something has knock you off position or you are not using autocursor").
3. Late: check once, in that order: knocked away from the trunk (walk back), axe not lit, smart cursor (flip and see). Then 5 s more.
   Still nothing: stop, keep a picture, exit 3. A hit stops it at once (the caller decides fight or flight).
Every run is logged in skills.log (skill.py)."""
import sys, time
a = sys.argv[1:]; sys.argv = ["x"]
import day, gamepad, windows as w, player as pl, skill as k
from day import ME, TILE, A, D
X = float(a[0]) / 1.3187; CHOP = float(a[1]) if len(a) > 1 else 5


def main():
    w.bring_to_front(gamepad.hwnd()); time.sleep(.1); h = day.Hands(); s = pl.Screen(); f = pl.Feel(); s.look(); f.look(s)
    trunk = f.x + (X - ME[0])
    why = k.walk(h, s, f, trunk, 1.8, "walk to tree")
    if why: print(f"tree: stopped on the way ({why})"); return 3
    if not k.hold(h, day.AXE, s): print("tree: the axe will not light"); return 3
    sm = k.smart(h, s, True, 1 if trunk > f.x else -1, -.15); s.look(); loot = k.Loot(s); L0 = k.hearts(s) or 0
    b = k.Budget("chop tree", CHOP, CHOP, "wood on the bar"); spot = f.x; got = 0; checked = False
    while True:
        s.look(); f.look(s); rel = trunk - f.x
        if not k.front(): h.free(); b.end("game not in front", False); return 3
        ok, L = k.life_ok(s, L0); L0 = max(L0, L) if ok else L0
        if not ok: h.free(); b.end(f"hit: heart pixels {L0} -> {L}", False); return 3
        if day.WOOD in loot.changed(s):
            got += 1; b.progress()
            if got == 1: b.seconds = b.used() + 1.5                     # the tree is down: 1.5 s more to pick up the logs
        late = b.late()
        if late and got: h.free(); b.end(f"tree down, wood picked up", True, smart=sm); return 0
        if late and not checked:
            checked = True; h.use(False); s.look(); fix = []
            if abs(f.x - spot) > 1.2 * TILE or abs(rel) > 3 * TILE:
                fix.append(f"knocked {abs(f.x - spot) / TILE:.1f} tiles off: walking back")
                if k.walk(h, s, f, trunk, 1.8, "walk to tree"): h.free(); b.end("could not get back to the trunk", False); return 3
                spot = f.x
            if day.lit_slot(s) != day.AXE: fix.append("axe not lit"); k.hold(h, day.AXE, s)
            if not fix: fix.append("smart cursor flipped"); day.key(day.CTRL, True); time.sleep(.1); day.key(day.CTRL, False); sm = None
            day.say("tree late, checked: " + "; ".join(fix)); b.seconds = b.used() + CHOP; b.progress(); continue
        if late:
            from PIL import Image
            import os
            pic = os.path.join(day.SHOTS, time.strftime("%H%M%S") + "_tree_late.png"); Image.fromarray(s.crop(0, (0, 0, 1456, 819)).copy()).save(pic)
            h.free(); w.park(); b.end(f"{late} even after the checks; frozen, picture {pic}", False, smart=sm); return 3
        if sm: k.far(h, 1 if rel > 0 else -1, -.15)                     # smart cursor: far along the line toward the trunk
        else: h.aim(ME[0] + rel, ME[1] - TILE)                          # no smart cursor (or unknown): straight at the trunk
        h.use(True)


if __name__ == "__main__":
    code = main(); day.Hands().free(); sys.exit(code)
