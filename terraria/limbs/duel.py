"""duel.py [FAR_TILES] [BUDGET]: kill what comes near with the sword, one at a time.

Targets: moving things (player.Tracker) and health bars (a bar alone is a wounded creature I could not see moving). Walk into reach,
point past it (pointing AT it hides it from the motion eye), swing.
Outcome: its bar goes from green to yellow to red, then it is gone. Budget 30 s a kill on flat land (the player, 19 Dec: "not able to
kill a slime under 30 seconds on flat land definitely means sth wrong"); no damage for 10 s = check once (sword lit, in reach,
reachable at all), then stop and say why: the planner changes the strategy. Ends OK when nothing is near for 2.5 s. Logged in skills.log."""
import sys, time, math
a = sys.argv[1:]; sys.argv = ["x"]
import numpy as np
import day, gamepad, windows as w, player as pl, skill as k
from day import ME, TILE, A, D
FAR = float(a[0]) if a else 10; PER = float(a[1]) if len(a) > 1 else 30


def health(s, x, y):
    """How full a bar under a creature looks, 0..1 from its colour (green 1, yellow .5, red 0); None if no bar there."""
    g = s.crop(0, (x - 14, y + 20, x + 14, y + 32)).reshape(-1, 3).astype(int)
    m = g[(g[:, :2].max(1) > 60) & (g[:, 2] < g[:, :2].max(1) * .42)]
    if len(m) < 8: return None
    r, gr = m[:, 0].mean(), m[:, 1].mean()
    return float(.5 * gr / r) if gr < r else float(.5 + .5 * (1 - r / max(gr, 1)))


def main():
    w.bring_to_front(gamepad.hwnd()); time.sleep(.1); h = day.Hands(); s = pl.Screen(); f = pl.Feel(); eye = pl.Tracker()
    if not k.hold(h, day.SWORD, s): print("duel: the sword will not light"); return 3
    s.look(); f.look(s); L0 = k.hearts(s) or 0
    b = k.Budget("kill", PER, 10, "damage to the target"); kills = 0; quiet = time.time(); low = 9.0; had_bar = None; checked = False; tgt = None
    side = 1; prevL = L0; hurt = -9.0; gone = None                       # death 67: a foe ON me is invisible (my body is blanked) and was counted as killed
    while True:
        s.look(); f.look(s); now = s.time
        if not k.front(): h.free(); b.end("game not in front", False, kills=kills); return 3
        ok, L = k.life_ok(s, L0, .25); L0 = max(L0, L) if ok else L0
        if not ok: h.free(); b.end(f"losing: heart pixels {L0} -> {L}", False, kills=kills); return 3
        if L and prevL and L < prevL - 15: hurt = now
        prevL = L or prevL
        foes = eye.look(s, f); cand = []
        for q in foes:
            x, y = q.at(now); x, y = x - f.x + ME[0], y - f.y + ME[1]; cand.append((math.hypot(x - ME[0], y - ME[1]), x, y))
        for x, y in eye.bars[1]: cand.append((math.hypot(x - ME[0], y - ME[1]) - TILE, x, y))     # wounded ones first
        cand = [c for c in cand if c[0] < FAR * TILE and abs(c[2] - ME[1]) < 6 * TILE]
        if not cand and now - hurt < 1.5:
            # hit with nothing in sight = it is on me or hidden: swing at the side it was last on, never count it dead
            h.keys(set()); h.stab(ME[0] + side * 2 * TILE, ME[1]); h.use(True); quiet = time.time(); gone = None; continue
        if not cand:
            h.use(False); h.keys(set()); gone = gone or now
            if had_bar is not None and now - gone > 1.0 and now - hurt > 1.5:
                kills += 1; had_bar = None; low = 9.0; b.end(f"kill {kills}", True); b = k.Budget("kill", PER, 10, "damage to the target"); checked = False
            if time.time() - quiet > 2.5:
                h.free(); day.say(f"duel: {kills} killed, nothing near now"); return 0
            continue
        quiet = time.time(); gone = None; d, x, y = min(cand); tgt = (x, y)
        if abs(x - ME[0]) > .3 * TILE: side = 1 if x > ME[0] else -1
        hp = health(s, x, y)
        if hp is not None:
            had_bar = now
            if hp < low - .08: low = hp; b.progress()
        late = b.late()
        if late and not checked:
            checked = True; fix = []
            if day.lit_slot(s) != day.SWORD: k.hold(h, day.SWORD, s); fix.append("sword was not lit")
            if abs(y - ME[1]) > 3 * TILE: fix.append(f"target {(ME[1] - y) / TILE:+.0f} tiles above me: out of reach on foot")
            if not fix: fix.append(f"target {d / TILE:.1f} tiles away and in reach, yet no damage")
            day.say("duel late, checked: " + "; ".join(fix)); b.seconds = b.used() + 10; b.progress(); continue
        if late:
            h.free(); b.end(f"{late}; target at {(x - ME[0]) / TILE:+.1f}, {(ME[1] - y) / TILE:+.1f} tiles: change the strategy", False, kills=kills); return 3
        dx = x - ME[0]
        h.keys({D if dx > 0 else A} if abs(dx) > 2 * TILE else set())
        if abs(x - ME[0]) < .3 * TILE: x = ME[0] + side * 2 * TILE                 # on top of me: swing at its side, not at my own centre
        h.stab(x, y); h.use(d < 4 * TILE)


if __name__ == "__main__":
    code = main(); day.Hands().free(); sys.exit(code)
