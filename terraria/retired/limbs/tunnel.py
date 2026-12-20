"""tunnel.py a|d COLUMNS [TORCHES_IN_BAG=15] [EVERY=8]   dig a 3-high tunnel sideways, leave a torch trail, and stop at a light leak.

Why (docs/explore_light_2026-12-19.md): light goes only about 3 tiles into rock, so digging shows almost nothing; open air carries
light far. So a tunnel is for travel, and its sense is the LEAK: when the readable share of the view ahead (4-30 tiles ahead,
10 up or down) rises above what rock allows, there is air there, an opening. Then stop and look.

Each column: mine the three tiles in front (feet, middle, head; exact aim, smart cursor off so the aim is the tile), each until a
block comes onto the bar or 1.6 s; step one tile. A torch on the wall behind me every EVERY columns, checked by a new flame
(self-lit, so it is seen in any dark); 4 torches stay in the bag for the way back. Outcome: columns walked. Budget 3.5 s a column
+ 3 s; nothing for 6 s = check once (pickaxe lit; I did not move = a block is left, mine it again), then stop with exit 3.
A hit stops at once. Exit 0 = leak found or all columns done (both said)."""
import os, sys, time
a = sys.argv[1:]; sys.argv = ["x"]
import numpy as np
import day, gamepad, windows as w, player as pl, skill as k, light as L
from day import ME, TILE
TORCH = 6
D = 1 if (a[0] if a else "d") == "d" else -1; COLS = int(a[1]) if len(a) > 1 else 10
BAG = int(a[2]) if len(a) > 2 else 15; EVERY = int(a[3]) if len(a) > 3 else 8
PIC = os.environ.get("PIC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tunnel.png"))


def ahead(s):
    """Readable share 4-30 tiles ahead, from 10 tiles up to 10 down (rock alone gives about 0-3 %)."""
    g, m, q = L.view(s); H, W = m.shape
    x0, x1 = sorted((ME[0] + D * 4 * TILE, ME[0] + D * 30 * TILE)); y0, y1 = ME[1] - 10 * TILE, ME[1] + 10 * TILE
    box = m[int(max(0, y0) * q):int(min(819, y1) * q), int(max(0, x0) * q):int(min(1456, x1) * q)]
    return float(box.mean()) if box.size else 0.0


def flames(s, x, y):
    g = s.crop(0, (x - 20, y - 20, x + 20, y + 20)).astype(int)
    return int(((g[..., 0] > 230) & (g[..., 1] > 170) & (g[..., 2] < 140)).sum())


def torch(h, s):
    """Both flame counts with the PICKAXE in hand: a held torch burns in my hand and made 'before' 127, 'after' 40 while the torch
    stood on the wall (19 Dec)."""
    x, y = ME[0] - D * .3 * TILE, ME[1] - .4 * TILE
    h.aim(x, y); time.sleep(.1); s.look(); f0 = flames(s, x, y)
    if not k.hold(h, TORCH, s):
        s.look(); g = s.crop(0, (0, 0, 470, 95)); from PIL import Image
        Image.fromarray(g).save(os.path.join(os.path.dirname(PIC), "torch_fail_bar.png")); k.hold(h, day.PICK, s)
        return f"torch slot will not light (lit: {day.lit_slot(s)}; bar saved)"
    h.aim(x, y); time.sleep(.1); h.use(True); time.sleep(.25); h.use(False); time.sleep(.1)
    k.hold(h, day.PICK, s); time.sleep(.15); s.look(); f1 = flames(s, x, y)
    return None if f1 > f0 + 6 else f"no new flame ({f0} -> {f1})"


def mine(h, s, f, loot, y):
    h.aim(ME[0] + D * 1.3 * TILE, y); time.sleep(.05); h.use(True); t = time.time(); got = False
    while time.time() - t < .9:                                     # 1.6 s on air tiles made columns 4.4 s (19 Dec); a block left is mined on the next pass
        time.sleep(.08); s.look(); f.look(s)                         # Feel needs pictures under 0.5 s apart (19 Dec: 12 tiles walked, 0 counted)
        if loot.changed(s): got = True; time.sleep(.1); break
    h.use(False); return got


def main():
    w.bring_to_front(gamepad.hwnd()); time.sleep(.1); h = day.Hands(); s = pl.Screen(); f = pl.Feel()
    if not k.hold(h, day.PICK, s): print("tunnel: the pickaxe will not light"); return 3
    k.smart(h, s, False, D, 0); s.look(); f.look(s)
    s.look(); f.look(s); loot = k.Loot(s); L0 = k.hearts(s) or 0; base = ahead(s); placed = 0; cols = 0; checked = 0
    b = k.Budget("tunnel", COLS * 3.5 + 3, 6, "columns"); day.say(f"tunnel {'east' if D > 0 else 'west'} {COLS}: ahead readable {base:.1%} at the start")
    while cols < COLS:
        if not k.front(): h.free(); b.end("game not in front", False, cols=cols); return 3
        s.look(); ok, Lh = k.life_ok(s, L0); L0 = max(L0, Lh) if ok else L0
        if not ok: h.free(); L.stretch(s, PIC); b.end(f"hit: heart pixels {L0} -> {Lh}", False, cols=cols); return 3
        x0 = f.x; blocks = 0
        for y in (ME[1] + 1.05 * TILE, ME[1], ME[1] - TILE):
            blocks += mine(h, s, f, loot, y)
        h.keys({ord("D") if D > 0 else ord("A")}); t1 = time.time()
        while time.time() - t1 < .24: s.look(); f.look(s)
        h.keys(set()); t1 = time.time()
        while time.time() - t1 < .12: s.look(); f.look(s)
        moved = abs(f.x - x0) / TILE
        if moved > .5 or blocks: b.progress()
        if moved > .5: cols += 1
        day.say(f"column: moved {moved:.1f} tiles, blocks {blocks}, cols {cols}")
        late = b.late()
        if late and checked < 1:
            checked += 1; lit = (s.look(), day.lit_slot(s))[1]
            s.look(); f.look(s); fix = "pickaxe was not lit" if lit != day.PICK and k.hold(h, day.PICK, s) else "I did not move: mining the column again"
            day.say("tunnel late, checked: " + fix); b.seconds = b.used() + 8; b.progress(); continue
        if late: h.free(); s.look(); L.stretch(s, PIC); b.end(late + " (change the way)", False, cols=cols); return 3
        if cols and cols % EVERY == 0 and moved > .5 and placed < BAG - 4:
            why = torch(h, s); s.look(); f.look(s); placed += why is None; day.say(f"torch {placed}: " + (why or "placed"))
        s.look(); leak = ahead(s)
        if leak > max(.12, base + .08):
            h.free(); L.stretch(s, PIC); b.end(f"light leak ahead: {leak:.0%} readable (rock gives {base:.0%}) after {cols} columns", True, cols=cols, torches=placed)
            return 0
    h.free(); s.look(); L.stretch(s, PIC)
    b.end(f"{cols} columns, no opening (ahead {ahead(s):.0%})", True, cols=cols, torches=placed); return 0


if __name__ == "__main__":
    try: sys.exit(main())
    finally: day.Hands().free()
